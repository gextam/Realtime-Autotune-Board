/* Audio port. The ADC (PCM4220) is the clock master: it sends bit clock, word clock and data; the DAC (PCM1794A)
 * listens to the same clocks. SAI1 block A is a slave transmitter on those clocks (to the DAC), block B a slave
 * receiver locked to block A (from the ADC). Format: I2S, 24 bits in 32-bit slots, 96 kHz.
 * DMA moves the samples; an interrupt fires every AUDIO_BLOCK frames and runs the pitch corrector. */
#include "board.h"
#include "vt_tuner.h"
#include "vt_math.h"

#define NW (AUDIO_BLOCK * 2 * 2)       /* words in each DMA ring: two halves of AUDIO_BLOCK stereo frames */
#define SAI_CLEAR (SAI_xCLRFR_COVRUDR | SAI_xCLRFR_CMUTEDET | SAI_xCLRFR_CWCKCFG | SAI_xCLRFR_CCNRDY \
                   | SAI_xCLRFR_CAFSDET | SAI_xCLRFR_CLFSDET)
/* DMA buffers live in the AXI RAM, which every bus master can reach */
static int32_t rxbuf[NW] __attribute__((section(".dma"), aligned(32)));
static int32_t txbuf[NW] __attribute__((section(".dma"), aligned(32)));

vt_tuner_t tuner;
volatile uint32_t audio_blocks, audio_late, audio_errors, audio_cycles_avg, audio_cycles_max;
static float inb[AUDIO_BLOCK], outb[AUDIO_BLOCK];
static volatile float gain_target;
static float gain;

void audio_mute(int on) { gain_target = on ? 0.0f : 1.0f; }

void DMA1_Stream1_IRQHandler(void)
{
    uint32_t t0 = DWT->CYCCNT;
    uint32_t f = DMA1->LISR;
    DMA1->LIFCR = f & (DMA_LIFCR_CFEIF1 | DMA_LIFCR_CDMEIF1 | DMA_LIFCR_CTEIF1 | DMA_LIFCR_CHTIF1 | DMA_LIFCR_CTCIF1);
    if (!(f & (DMA_LISR_HTIF1 | DMA_LISR_TCIF1))) return;
    if ((f & DMA_LISR_HTIF1) && (f & DMA_LISR_TCIF1)) audio_late++;         /* a block was missed */

    /* the half of the receive ring that has just been filled */
    const int32_t *rx = (DMA1_Stream1->NDTR > NW / 2) ? rxbuf + NW / 2 : rxbuf;
    /* the half of the transmit ring the DAC is not being fed from right now */
    int32_t *tx = (DMA1_Stream0->NDTR > NW / 2) ? txbuf + NW / 2 : txbuf;

    /* both ADC channels carry the same microphone signal: averaging them lowers the converter noise by 3 dB */
    for (int i = 0; i < AUDIO_BLOCK; i++) {
        int32_t l = (int32_t)((uint32_t)rx[2 * i] << 8), r = (int32_t)((uint32_t)rx[2 * i + 1] << 8);
        inb[i] = ((float)l + (float)r) * (0.5f / 2147483648.0f);
    }
    vt_tuner_audio(&tuner, inb, outb, AUDIO_BLOCK);
    float g = gain, gt = gain_target;
    for (int i = 0; i < AUDIO_BLOCK; i++) {
        if (g < gt) { g += 1.0f / 480.0f; if (g > gt) g = gt; }
        else if (g > gt) { g -= 1.0f / 480.0f; if (g < gt) g = gt; }
        float y = vt_clampf(outb[i] * g * OUT_POLARITY, -1.0f, 1.0f);
        uint32_t q = (uint32_t)(int32_t)(y * 8388607.0f) & 0x00FFFFFFu;
        tx[2 * i] = (int32_t)q;
        tx[2 * i + 1] = (int32_t)q;                         /* both DAC channels are summed in the output stage */
    }
    gain = g;

    uint32_t dt = DWT->CYCCNT - t0;
    audio_cycles_avg += ((int32_t)dt - (int32_t)audio_cycles_avg) / 64;
    if (dt > audio_cycles_max) audio_cycles_max = dt;
    audio_blocks++;
}

static void sai_stop(void)
{
    NVIC_DisableIRQ(DMA1_Stream1_IRQn);
    SAI1_Block_A->CR1 &= ~(SAI_xCR1_SAIEN | SAI_xCR1_DMAEN);
    SAI1_Block_B->CR1 &= ~(SAI_xCR1_SAIEN | SAI_xCR1_DMAEN);
    for (uint32_t n = 0; n < 4000000u && ((SAI1_Block_A->CR1 | SAI1_Block_B->CR1) & SAI_xCR1_SAIEN); n++) { }
    DMA1_Stream0->CR &= ~DMA_SxCR_EN;
    DMA1_Stream1->CR &= ~DMA_SxCR_EN;
    for (uint32_t n = 0; n < 4000000u && ((DMA1_Stream0->CR | DMA1_Stream1->CR) & DMA_SxCR_EN); n++) { }
}

void audio_init(void)
{
    vt_tuner_init(&tuner);
    RCC->APB2ENR |= RCC_APB2ENR_SAI1EN;
    RCC->AHB1ENR |= RCC_AHB1ENR_DMA1EN;
    (void)RCC->AHB1ENR;
}

void audio_start(void)
{
    sai_stop();
    for (int i = 0; i < NW; i++) { rxbuf[i] = 0; txbuf[i] = 0; }

    /* frame: 64 bit clocks, word clock low for the first 32 (left), starting one bit before the data (I2S) */
    const uint32_t frcr = (63u << SAI_xFRCR_FRL_Pos) | (31u << SAI_xFRCR_FSALL_Pos) | SAI_xFRCR_FSDEF | SAI_xFRCR_FSOFF;
    /* two 32-bit slots, both used */
    const uint32_t slotr = (2u << SAI_xSLOTR_SLOTSZ_Pos) | (1u << SAI_xSLOTR_NBSLOT_Pos) | (3u << SAI_xSLOTR_SLOTEN_Pos);
    /* 24-bit data; outputs change on the falling bit-clock edge, inputs are read on the rising edge.
     * Bring-up: if the received audio is noisy or 6 dB out, the ADC data edge is the first thing to check (CKSTR). */
    SAI1->GCR = 0;
    SAI1_Block_A->CR1 = (2u << SAI_xCR1_MODE_Pos) | (6u << SAI_xCR1_DS_Pos) | SAI_xCR1_CKSTR;                 /* slave transmitter */
    SAI1_Block_A->CR2 = (2u << SAI_xCR2_FTH_Pos) | SAI_xCR2_FFLUSH;
    SAI1_Block_A->FRCR = frcr;
    SAI1_Block_A->SLOTR = slotr;
    SAI1_Block_B->CR1 = (3u << SAI_xCR1_MODE_Pos) | (6u << SAI_xCR1_DS_Pos) | SAI_xCR1_CKSTR
                      | (1u << SAI_xCR1_SYNCEN_Pos);                                                         /* slave receiver, clocked by block A */
    SAI1_Block_B->CR2 = SAI_xCR2_FFLUSH;
    SAI1_Block_B->FRCR = frcr;
    SAI1_Block_B->SLOTR = slotr;
    SAI1_Block_A->CLRFR = SAI_CLEAR;
    SAI1_Block_B->CLRFR = SAI_CLEAR;

    /* DMA1 stream 0: memory to DAC; stream 1: ADC to memory, with the half- and full-ring interrupts */
    DMAMUX1_Channel0->CCR = 87u;                            /* request line of SAI1 block A */
    DMAMUX1_Channel1->CCR = 88u;                            /* request line of SAI1 block B */
    DMA1->LIFCR = DMA_LIFCR_CFEIF0 | DMA_LIFCR_CDMEIF0 | DMA_LIFCR_CTEIF0 | DMA_LIFCR_CHTIF0 | DMA_LIFCR_CTCIF0
                | DMA_LIFCR_CFEIF1 | DMA_LIFCR_CDMEIF1 | DMA_LIFCR_CTEIF1 | DMA_LIFCR_CHTIF1 | DMA_LIFCR_CTCIF1;
    DMA1_Stream0->PAR = (uint32_t)&SAI1_Block_A->DR;
    DMA1_Stream0->M0AR = (uint32_t)txbuf;
    DMA1_Stream0->NDTR = NW;
    DMA1_Stream0->FCR = 0;
    DMA1_Stream0->CR = DMA_SxCR_DIR_0 | DMA_SxCR_CIRC | DMA_SxCR_MINC | DMA_SxCR_PSIZE_1 | DMA_SxCR_MSIZE_1 | DMA_SxCR_PL_1;
    DMA1_Stream1->PAR = (uint32_t)&SAI1_Block_B->DR;
    DMA1_Stream1->M0AR = (uint32_t)rxbuf;
    DMA1_Stream1->NDTR = NW;
    DMA1_Stream1->FCR = 0;
    DMA1_Stream1->CR = DMA_SxCR_CIRC | DMA_SxCR_MINC | DMA_SxCR_PSIZE_1 | DMA_SxCR_MSIZE_1 | DMA_SxCR_PL_1 | DMA_SxCR_PL_0
                     | DMA_SxCR_HTIE | DMA_SxCR_TCIE;
    DMA1_Stream0->CR |= DMA_SxCR_EN;
    DMA1_Stream1->CR |= DMA_SxCR_EN;

    NVIC_SetPriority(DMA1_Stream1_IRQn, 1);
    NVIC_EnableIRQ(DMA1_Stream1_IRQn);
    SAI1_Block_B->CR1 |= SAI_xCR1_DMAEN;
    SAI1_Block_A->CR1 |= SAI_xCR1_DMAEN;
    SAI1_Block_B->CR1 |= SAI_xCR1_SAIEN;                    /* the locked block first, then the one that takes the clocks */
    SAI1_Block_A->CR1 |= SAI_xCR1_SAIEN;
}

/* Restart the port if it lost the frame (for example after a glitch on the clock lines). */
void audio_check(void)
{
    static uint32_t last_blocks, stalled;
    uint32_t sr = SAI1_Block_A->SR | SAI1_Block_B->SR;
    int bad = (sr & (SAI_xSR_AFSDET | SAI_xSR_LFSDET)) != 0;
    if (sr & SAI_xSR_OVRUDR) {
        SAI1_Block_A->CLRFR = SAI_xCLRFR_COVRUDR;
        SAI1_Block_B->CLRFR = SAI_xCLRFR_COVRUDR;
        audio_errors++;
    }
    stalled = audio_blocks == last_blocks ? stalled + 1 : 0;
    last_blocks = audio_blocks;
    if (bad || stalled >= 3) {
        audio_errors++;
        stalled = 0;
        audio_start();
    }
}
