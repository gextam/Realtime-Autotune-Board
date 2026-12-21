/* Front panel: knob, footswitch, five lamps, display.
 *   Knob turn        change the setting shown on the bottom line
 *   Knob press       next setting          Knob hold     save all settings as the power-on defaults
 *   Footswitch tap   correction on / off   Footswitch hold   wire bypass (relays) on / off
 */
#include "board.h"
#include "screen.h"
#include "vt_tuner.h"
#include "vt_math.h"

extern vt_tuner_t tuner;
enum { IT_KEY, IT_SCALE, IT_SPEED, IT_AMOUNT, IT_GAIN, IT_PHANTOM, IT_LEVEL, IT_A4, IT_INFO, IT_COUNT };
static const uint16_t speeds[] = { 0, 5, 10, 15, 20, 30, 40, 60, 80, 100, 150, 200, 300, 400 };
#define NSPEEDS ((int)(sizeof speeds / sizeof speeds[0]))

typedef struct { uint8_t down, lng; uint16_t cnt, held; } button_t;
static settings_t set;
static button_t b_knob, b_foot;
static int item, enc_acc;
static int16_t enc_last;
static uint8_t bypass = 1, muted = 1;
static uint32_t unmute_at, clip_until, msg_until;
static const char *msg;
static float meter;                    /* input peak, slowly falling */

/* 1 = tapped (reported on release), 2 = held for 0.8 s (reported once) */
static int button(button_t *b, int pressed)
{
    if (pressed != b->down) {
        if (++b->cnt >= 8) {
            b->cnt = 0;
            b->down = (uint8_t)pressed;
            if (pressed) { b->held = 0; b->lng = 0; }
            else if (!b->lng) return 1;
        }
    } else {
        b->cnt = 0;
    }
    if (b->down && !b->lng && ++b->held >= 800) { b->lng = 1; return 2; }
    return 0;
}

static void lamp(int pin, int on) { if (on) PIN_HI(LED_PORT, pin); else PIN_LO(LED_PORT, pin); }

static void apply_tuner(void)
{
    tuner.set.key = set.key;
    tuner.set.scale = set.scale;
    tuner.set.speed_ms = (float)set.speed_ms;
    tuner.set.amount = (float)set.amount * 0.01f;
    tuner.set.a4 = (float)set.a4_x10 * 0.1f;
    tuner.set.enabled = set.enabled;
}

/* silence the processed path, and let it back in after `ms` (long enough for whatever was switched to settle) */
static void quiet(uint32_t ms)
{
    audio_mute(1);
    muted = 1;
    unmute_at = sys_ms + ms;
}

static void set_phantom(int on)
{
    quiet(on ? 2500u : 1000u);
    delay_ms(8);
    if (on) PIN_HI(PH_EN_PORT, PH_EN_PIN); else PIN_LO(PH_EN_PORT, PH_EN_PIN);
}

static void set_level(int line)
{
    quiet(40);
    delay_ms(8);
    if (line) PIN_HI(RLY_LVL_PORT, RLY_LVL_PIN); else PIN_LO(RLY_LVL_PORT, RLY_LVL_PIN);
}

static void set_bypass(int on)
{
    bypass = (uint8_t)on;
    if (on) {
        audio_mute(1);
        muted = 1;                     /* stays silent until the relays are engaged again */
        delay_ms(8);
        PIN_LO(RLY_BYP_PORT, RLY_BYP_PIN);
    } else {
        PIN_HI(RLY_BYP_PORT, RLY_BYP_PIN);
        quiet(set.phantom ? 2500u : 40u);                  /* phantom reaches the microphone only through the relay */
    }
}

static void change(int d)
{
    int v;
    switch (item) {
    case IT_KEY:    set.key = (uint8_t)((set.key + 12 + d % 12) % 12); break;
    case IT_SCALE:  set.scale = (uint8_t)((set.scale + VT_NUM_SCALES + d % VT_NUM_SCALES) % VT_NUM_SCALES); break;
    case IT_SPEED:
        for (v = 0; v < NSPEEDS - 1 && speeds[v] < set.speed_ms; v++) { }
        v += d;
        set.speed_ms = speeds[v < 0 ? 0 : (v >= NSPEEDS ? NSPEEDS - 1 : v)];
        break;
    case IT_AMOUNT: v = set.amount + 5 * d; set.amount = (uint8_t)(v < 0 ? 0 : (v > 100 ? 100 : v)); break;
    case IT_GAIN:
        v = set.gain_db + d;
        if (v < 10) v = d > 0 ? 10 : 0;                    /* the preamplifier has 0 dB and 10..65 dB, nothing between */
        if (v > 65) v = 65;
        set.gain_db = (uint8_t)v;
        pga_set_gain(v);
        break;
    case IT_PHANTOM: v = d > 0; if (v != set.phantom) { set.phantom = (uint8_t)v; set_phantom(v); } break;
    case IT_LEVEL:   v = d > 0; if (v != set.line_out) { set.line_out = (uint8_t)v; set_level(v); } break;
    case IT_A4:     v = set.a4_x10 + 10 * d; set.a4_x10 = (uint16_t)(v < 4300 ? 4300 : (v > 4500 ? 4500 : v)); break;
    default: break;
    }
    apply_tuner();
}

static const char *item_text(void)
{
    static char t[24];
    char *p = t;
    switch (item) {
    case IT_KEY:     p = put_s(p, "Key: "); put_s(p, vt_key_name[set.key]); break;
    case IT_SCALE:   p = put_s(p, "Scale: "); put_s(p, vt_scale_name[set.scale]); break;
    case IT_SPEED:   p = put_s(p, "Speed: "); if (set.speed_ms) { p = put_i(p, set.speed_ms); put_s(p, " ms"); } else put_s(p, "instant"); break;
    case IT_AMOUNT:  p = put_s(p, "Amount: "); p = put_i(p, set.amount); put_s(p, " %"); break;
    case IT_GAIN:    p = put_s(p, "Mic gain: "); p = put_i(p, set.gain_db); put_s(p, " dB"); break;
    case IT_PHANTOM: p = put_s(p, "48V phantom: "); put_s(p, set.phantom ? "ON" : "off"); break;
    case IT_LEVEL:   p = put_s(p, "Output: "); put_s(p, set.line_out ? "line level" : "mic level"); break;
    case IT_A4:      p = put_s(p, "A4 = "); p = put_i(p, set.a4_x10 / 10); put_s(p, " Hz"); break;
    default:
        p = put_s(p, "CPU ");
        p = put_i(p, (int)(audio_cycles_avg / (CPU_HZ / 96000u * AUDIO_BLOCK / 100u)));
        p = put_s(p, "%  faults ");
        put_i(p, (int)(audio_errors + audio_late));
        break;
    }
    return t;
}

void ui_init(void)
{
    settings_load(&set);
    apply_tuner();
    pga_set_gain(set.gain_db);
    if (set.line_out) PIN_HI(RLY_LVL_PORT, RLY_LVL_PIN);
    if (set.phantom) PIN_HI(PH_EN_PORT, PH_EN_PIN);

    /* knob: timer 4 counts both edges of both contacts, two counts per click */
    RCC->APB1LENR |= RCC_APB1LENR_TIM4EN;
    (void)RCC->APB1LENR;
    TIM4->CR1 = 2u << TIM_CR1_CKD_Pos;
    TIM4->SMCR = 3u << TIM_SMCR_SMS_Pos;
    TIM4->CCMR1 = (1u << TIM_CCMR1_CC1S_Pos) | (1u << TIM_CCMR1_CC2S_Pos) | (15u << TIM_CCMR1_IC1F_Pos) | (15u << TIM_CCMR1_IC2F_Pos);
    TIM4->CCER = 0;
    TIM4->ARR = 0xFFFF;
    TIM4->CNT = 0;
    TIM4->CR1 |= TIM_CR1_CEN;
    enc_last = 0;

    /* leave wire bypass: the relays put the pedal in the signal path, then the sound is faded in */
    set_bypass(0);
}

void ui_tick(void)
{
    static uint32_t n;
    uint32_t now = sys_ms;
    n++;

    /* knob */
    int16_t c = (int16_t)TIM4->CNT;
    enc_acc += (int16_t)(c - enc_last) * ENC_DIR;
    enc_last = c;
    int steps = enc_acc / 2;
    if (steps) { enc_acc -= steps * 2; change(steps); }
    switch (button(&b_knob, !PIN_IN(ENC_SW_PORT, ENC_SW_PIN))) {
    case 1: item = (item + 1) % IT_COUNT; break;
    case 2:
        msg = settings_save(&set) >= 0 ? "Settings saved" : "SAVE FAILED";
        msg_until = now + 1500u;
        break;
    default: break;
    }
    /* footswitch */
    switch (button(&b_foot, !PIN_IN(FOOTSW_PORT, FOOTSW_PIN))) {
    case 1: if (!bypass) { set.enabled = !set.enabled; apply_tuner(); } else set_bypass(0); break;
    case 2: set_bypass(!bypass); break;
    default: break;
    }
    if (muted && !bypass && (int32_t)(now - unmute_at) >= 0) { audio_mute(0); muted = 0; }

    if (n % 10u) return;               /* the rest runs 100 times a second */
    float pk = tuner.peak;
    tuner.peak = 0.0f;
    meter = pk > meter ? pk : meter * 0.93f;
    if (pk > 0.89f || (ADC_OVF_PORT->IDR & 3u)) clip_until = now + 400u;
    int clip = (int32_t)(clip_until - now) > 0;
    int voiced = tuner.voiced && !bypass, cents = (int)tuner.cents_off;
    lamp(LED_CLIP_PIN, clip);
    lamp(LED_ACTIVE_PIN, !bypass && set.enabled);
    lamp(LED_TUNE_PIN, voiced && cents >= -8 && cents <= 8);
    lamp(LED_FLAT_PIN, voiced && cents < -8);
    lamp(LED_SHARP_PIN, voiced && cents > 8);
    if (n % 100u == 0) audio_check();

    if (n % 50u) return;               /* display: 20 times a second */
    screen_t s;
    s.voiced = (uint8_t)voiced;
    s.enabled = set.enabled;
    s.bypass = bypass;
    s.phantom = set.phantom;
    s.clip = (uint8_t)clip;
    s.note = tuner.note;
    s.cents = cents;
    s.level_db = meter > 0.001f ? (int)(6.0206f * vt_log2f(meter)) : -60;
    s.gain_db = set.gain_db;
    s.item = (int32_t)(msg_until - now) > 0 && msg ? msg : item_text();
    screen_draw(&s);
}
