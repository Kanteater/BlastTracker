#pragma once

// The drum engine: plays a recipe (tones + noise + a strike) as a drum hit, live.
// Every hit is made from scratch. There is no recording in here, and no stored
// version per velocity: how hard the hit is changes the recipe's numbers by rule.
//
// This is the real-time version of research/recipe (engine.py, behave.py,
// wires.py, tick.py), which stays the reference. Tests/run_drum_test.sh compares
// the two. Plain C++ on purpose: no JUCE, no locks, no allocation while playing.
//
// Two kinds of time: "own" time is the drum's, in which the recipe is written;
// host time is samples / sample rate. They differ only when a note plays the drum
// like a sampler would (lower = slower and longer, all of it).

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <map>
#include <memory>
#include <mutex>
#include <vector>

namespace pt::drum
{
constexpr int kKnots = 25, kBands = 30, kMaxTones = 160, kFreqs = 13, kMoments = 6, kPatterns = 8, kClickBands = 10, kMaxNotes = 1024;
constexpr int kDrives = 6, kStrengths = 11;          // loudness readings: ceiling at -6, 0, 6 ... 24 dB, strength 0, 10 ... 100 %
constexpr double kLabRate = 44100.0, kX0 = 0.002, kPi = 3.14159265358979323846;
constexpr float kDb = 0.11512925464970229f;          // ln(10) / 20

inline constexpr std::array<double, kKnots> KT { 0, .001, .002, .0035, .005, .0075, .011, .016, .023, .033, .047, .067, .095, .135,
                                                 .19, .27, .38, .54, .76, 1.08, 1.53, 2.2, 3.1, 4.4, 6.2 };
inline constexpr std::array<double, kFreqs + 1> kEdges { 30, 60, 90, 130, 200, 300, 450, 700, 1100, 1700, 2800, 4500, 8000, 16000 };
inline constexpr std::array<double, kMoments> kMom { .005, .018, .043, .082, .15, .265 };

inline double bandHz (int b)  { return 25.0 * std::pow (2.0, b / 3.0); }
inline double clickHz (int b) { return 700.0 * std::pow (2.0, b / 2.0); }
inline double smooth (double x) { x = std::clamp (x, 0.0, 1.0); return x * x * (3.0 - 2.0 * x); }
inline double reach (double f, double tau) { const double w = 2.0 * kPi * f * tau; return 1.0 / (1.0 + w * w); }
inline double softplus (double x) { return x > 30.0 ? x : std::log1p (std::exp (x)); }
inline double lerp (double a, double b, double w) { return a + (b - a) * w; }

using Row   = std::array<float, kKnots>;
using Table = std::array<std::array<double, kMoments>, kFreqs>;

//==============================================================================
// Random numbers that are the same on every computer and every play.
struct Rng
{
    uint64_t s;
    explicit Rng (uint64_t seed) : s (seed) {}
    static uint64_t mix (uint64_t z)
    {
        z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ull;
        z = (z ^ (z >> 27)) * 0x94d049bb133111ebull;
        return z ^ (z >> 31);
    }
    uint64_t next() { s += 0x9e3779b97f4a7c15ull; return mix (s); }
    double uniform() { return ((double) (next() >> 11) + 0.5) * (1.0 / 9007199254740992.0); }
    double normal()  { const double r = std::sqrt (-2.0 * std::log (uniform())); return r * std::cos (2.0 * kPi * uniform()); }
};

//==============================================================================
struct Cpx { float re, im; };

class FFT
{
public:
    explicit FFT (int size) : n (size), tw ((size_t) size / 2)
    {
        for (int i = 0; i < n / 2; ++i)
        {
            const double a = -2.0 * kPi * i / n;
            tw[(size_t) i] = { (float) std::cos (a), (float) std::sin (a) };
        }
    }

    // In place. inverse: without the 1/n.
    void run (Cpx* x, bool inverse) const
    {
        for (int i = 1, j = 0; i < n; ++i)
        {
            int bit = n >> 1;
            for (; j & bit; bit >>= 1) j ^= bit;
            j ^= bit;
            if (i < j) std::swap (x[i], x[j]);
        }
        for (int len = 2; len <= n; len <<= 1)
        {
            const int half = len / 2, step = n / len;
            for (int i = 0; i < n; i += len)
                for (int k = 0; k < half; ++k)
                {
                    const Cpx w = tw[(size_t) (k * step)];
                    const float wi = inverse ? -w.im : w.im;
                    Cpx& a = x[i + k]; Cpx& b = x[i + k + half];
                    const float br = b.re * w.re - b.im * wi, bi = b.re * wi + b.im * w.re;
                    b = { a.re - br, a.im - bi };
                    a = { a.re + br, a.im + bi };
                }
        }
    }

    const int n;
private:
    std::vector<Cpx> tw;
};

//==============================================================================
// Three seconds of plain hiss, cut into 30 bands (a third of an octave each). The
// same for every drum; a hit starts reading each band at a random place, so no two
// hits get the same noise. Shared by everything that runs at one sample rate.
class NoiseBank
{
public:
    explicit NoiseBank (double rate) : fs (rate)
    {
        size = 1;
        while (size < 2.7 * fs) size <<= 1;
        const FFT fft (size);
        std::vector<Cpx> z ((size_t) size);
        Rng rng (20261224);
        const double df = fs / size, top = std::min (22050.0, 0.499 * fs);

        for (int b = 0; b < kBands; b += 2)          // two bands per transform: real and imaginary part
        {
            std::fill (z.begin(), z.end(), Cpx { 0, 0 });
            double power[2] = { 0, 0 };
            for (int k = 1; k < size / 2 && k * df < top; ++k)
            {
                double share[2];
                bool any = false;
                for (int j = 0; j < 2; ++j) { share[j] = weight (b + j, k * df); power[j] += share[j] * df / 22050.0; any |= share[j] > 0; }
                if (! any) continue;
                const double p = std::sqrt (share[0]), q = std::sqrt (share[1]);
                const double ar = p * rng.normal(), ai = p * rng.normal(), br = q * rng.normal(), bi = q * rng.normal();
                z[(size_t) k]          = { (float) (ar - bi), (float) (ai + br) };
                z[(size_t) (size - k)] = { (float) (ar + bi), (float) (br - ai) };
            }
            fft.run (z.data(), true);
            for (int j = 0; j < 2; ++j)
            {
                auto& t = band[(size_t) (b + j)];
                t.resize ((size_t) size + kPad);
                double e = 0;
                for (int i = 0; i < size; ++i) { const float v = j == 0 ? z[(size_t) i].re : z[(size_t) i].im; t[(size_t) i] = v; e += (double) v * v; }
                const float g = (float) (std::sqrt (power[j]) / std::sqrt (e / size + 1e-30));
                for (int i = 0; i < size; ++i) t[(size_t) i] *= g;
                for (int i = 0; i < kPad; ++i) t[(size_t) (size + i)] = t[(size_t) i];
            }
        }
    }

    static double weight (int b, double f)
    {
        const double k = std::clamp (3.0 * std::log2 (std::max (f, 1e-3) / 25.0), 0.0, kBands - 1.0);
        return std::max (0.0, 1.0 - std::abs (k - b));
    }

    // Not for the audio thread: the first call at a sample rate builds the bank.
    static std::shared_ptr<const NoiseBank> get (double rate)
    {
        static std::mutex m;
        static std::map<int, std::weak_ptr<const NoiseBank>> all;
        const std::lock_guard<std::mutex> g (m);
        auto& w = all[(int) std::lround (rate)];
        if (auto s = w.lock()) return s;
        auto s = std::make_shared<const NoiseBank> (rate);
        w = s;
        return s;
    }

    static constexpr int kPad = 64;
    double fs;
    int size = 0;
    std::array<std::vector<float>, kBands> band;
};

//==============================================================================
// The click's pulse: ten loudness values over pitch, made as tight as they allow
// (minimum phase). Sums and one transform, because the values add up in dB.
class ClickMaker
{
public:
    static constexpr int kN = 2048, kLen = 400;

    ClickMaker() : fft (kN)
    {
        std::vector<double> v ((size_t) kHalf + 1);
        for (int j = 0; j <= kClickBands; ++j)
        {
            for (int k = 0; k <= kHalf; ++k)
            {
                const double o = 2.0 * std::log2 (std::max (k * kLabRate / kN, 1.0) / clickHz (0));          // place among the ten
                if (j < kClickBands)
                    v[(size_t) k] = std::max (0.0, 1.0 - std::abs (std::clamp (o, 0.0, kClickBands - 1.0) - j));
                else
                    v[(size_t) k] = std::max (-75.0, -24.0 * std::clamp (-o / 2, 0.0, 8.0) - 30.0 * std::clamp ((o - (kClickBands - 1)) / 2, 0.0, 2.0));
            }
            minPhase (v, part[(size_t) j]);
        }
    }

    // out: kLen samples at the lab's rate. Returns where the peak is.
    int make (const double* db, float* out) const
    {
        std::array<Cpx, kN> z;
        for (int k = 0; k <= kHalf; ++k)
        {
            float a = part[kClickBands][(size_t) k].re, p = part[kClickBands][(size_t) k].im;
            for (int j = 0; j < kClickBands; ++j) { a += (float) db[j] * part[(size_t) j][(size_t) k].re; p += (float) db[j] * part[(size_t) j][(size_t) k].im; }
            const float m = std::exp (a) / (float) kN;
            z[(size_t) k] = { m * std::cos (p), m * std::sin (p) };
        }
        z[0].im = z[kHalf].im = 0;
        for (int k = 1; k < kHalf; ++k) z[(size_t) (kN - k)] = { z[(size_t) k].re, -z[(size_t) k].im };
        fft.run (z.data(), true);
        int peak = 0;
        for (int i = 0; i < 200; ++i) if (std::abs (z[(size_t) i].re) > std::abs (z[(size_t) peak].re)) peak = i;
        for (int i = 0; i < kLen; ++i) out[i] = z[(size_t) i].re * (i < 300 ? 1.0f : 1.0f - (float) (i - 300) / 99.0f);
        return peak;
    }

    static const ClickMaker& get() { static const ClickMaker c; return c; }

private:
    static constexpr int kHalf = kN / 2;
    using Half = std::array<Cpx, kHalf + 1>;
    FFT fft;
    std::array<Half, kClickBands + 1> part;

    void minPhase (const std::vector<double>& db, Half& o) const
    {
        std::vector<Cpx> z ((size_t) kN);
        for (int k = 0; k < kN; ++k) z[(size_t) k] = { (float) (db[(size_t) (k <= kHalf ? k : kN - k)] * kDb / kN), 0 };
        fft.run (z.data(), true);
        for (int k = 0; k < kN; ++k) { z[(size_t) k].im = 0; z[(size_t) k].re *= k == 0 || k == kHalf ? 1.0f : k < kHalf ? 2.0f : 0.0f; }
        fft.run (z.data(), false);
        for (int k = 0; k <= kHalf; ++k) o[(size_t) k] = z[(size_t) k];
    }
};

//==============================================================================
struct Recipe
{
    // tones: pitch, fade speed, size and phase, share of the pitch drop, and a volume curve on top (dB at the knots)
    struct Tone { double f = 100, d = 10, c0 = 0, c1 = 0, share = 1; Row g {}; int group = 0; double slope = 0, own = 1; };          // own: how much of `free` it takes
    std::vector<Tone> tones;
    int nk = kKnots, groups = 0;          // how many knots the curves have
    double dur = 0.8;                     // how much of the sound the fitter heard (s)

    std::array<Row, kBands> e {};         // noise, dB
    std::array<double, kBands> eSlope {};
    double tau = .001, push0 = 0, push1 = 0, lB = -10, lk = 3;
    Row b {};                             // free shape of the pitch drop

    // behaviour: what a harder hit changes, and how hits differ (level by pitch and moment)
    Table slope {};
    std::array<Table, kPatterns> vary {};
    double at = 80, stretch = 1;          // how hard the fitted hit was (%); how much longer than a drum the sound lives
    bool snare = false;
    double free = 0;                      // dB by which every overtone goes its own way from hit to hit
    double drop = .04;                    // how the pitch drop follows the strength, log10 per dB
    double curve = 0;                     // dB; the tone changes fast right under a hard hit and ever less below (0 = evenly)

    double tail = 120;                    // after the part the fitter heard, tones go on fading at least this fast, dB/s

    // A hit d dB above or below the fitted one, as the tone feels it: the same 20 dB over the whole range, but most of
    // them right under a hard hit. 80 %, where most samples are, counts as hard; above it the tone goes on evenly.
    double felt (double d) const
    {
        if (curve <= 0) return d;
        auto b = [this] (double q) { return q > 0 ? q : -20.0 * (1.0 - std::exp (q / curve)) / (1.0 - std::exp (-20.0 / curve)); };
        const double here = std::min (0.0, .21 * (at - 80.0));
        return b (d + here) - b (here);
    }

    // An open hat or cymbal: up to a thousand steady notes, each fading by itself (hats_open.py). Kept
    // apart from the tones: they have no pitch drop and no curves of their own, only one per band
    // (lift, dB), so they cost next to nothing.
    struct Note { double f = 1000, d = 10, db = -60, phase = 0; int band = 0; double d2 = 10, db2 = -60; };          // d2, db2: in the soft hit
    std::vector<Note> notes;
    std::array<Row, kBands> lift {};
    double droop = 0;                     // dB per s^2: fades faster and faster (a pedal that keeps closing)
    double noteSpread = 2, noteTurn = .25;          // how much a note's level (dB) and phase (half turns) differ from hit to hit
    bool rings() const { return ! notes.empty(); }

    // Learned from a soft hit as well (hats_two.py): what is above is the hard one, this the soft one. Every
    // strength between them is worked out, straight in dB; softer or harder than both, only the volume changes.
    struct SoftHit { double at = 20, droop = 0; std::array<Row, kBands> e {}, lift {}; std::array<double, kBands> eSlope {}; };
    SoftHit soft;
    bool twoHits = false;
    double softly (double strength, double dynamics) const { return twoHits ? std::clamp (dynamics * (at - strength) / std::max (at - soft.at, 1.0), 0.0, 1.0) : 0.0; }

    bool wires = false, click = false;
    double on = .01, f0 = 190, half = 95, depth = 0, phase = 0;
    std::array<Row, kBands> crack {}, wire {}, bed {};
    double clickAt = 0;
    std::array<double, kClickBands> clickDb {};

    double top = 0, rate = 0, bits = 0;   // the sample's own clipping and sampler, 0 = none
    std::array<std::array<float, kStrengths>, kDrives> loud {};          // how loud a hit comes out, dB
    float refLoud = 0;                    // how loud a hit at 100 % should be

    // worked out by prepare()
    std::array<int, kKnots> mj {}; std::array<double, kKnots> mv {};
    double clickU = 0; int clickJ = 0, clickPeak = 0;
    double strongest = 190, main = 0;     // main: the main note's pitch if the file says it, else the strongest tone's

    static double slopeOf (const float* q, int n)
    {
        double su = 0, c = 0;
        auto use = [n] (int k) { return KT[(size_t) k] > .4 * KT[(size_t) n - 1] || k >= n - 2; };
        for (int k = 0; k < n; ++k) if (use (k)) { su += KT[(size_t) k]; ++c; }
        double num = 0, den = 0;
        for (int k = 0; k < n; ++k) if (use (k)) { const double u = KT[(size_t) k] - su / c; num += q[k] * u; den += u * u; }
        return den > 0 ? num / den : 0;
    }

    // Where a moment sits in the behaviour tables. A sound that lives longer than a drum goes through the same story more slowly.
    void moment (double t, int& j, double& v) const
    {
        if (t >= .01) t = .01 * std::pow (t / .01, std::log (15.0) / std::log (std::max (.15 * stretch, .011) / .01));
        const double x = std::log (t + kX0);
        j = 0;
        while (j < kMoments - 2 && x > std::log (kMom[(size_t) j + 1] + kX0)) ++j;
        const double a = std::log (kMom[(size_t) j] + kX0), z = std::log (kMom[(size_t) j + 1] + kX0);
        v = std::clamp ((x - a) / (z - a), 0.0, 1.0);
    }

    void prepare()
    {
        if (tones.size() > (size_t) kMaxTones) tones.resize ((size_t) kMaxTones);
        double most = -1;
        for (auto& t : tones)
        {
            t.slope = slopeOf (t.g.data(), nk);
            if (const double a = std::hypot (t.c0, t.c1); a > most) { most = a; strongest = t.f; }
        }
        if (main > 0)
        {
            strongest = main;
            // a tone that carries much of the drum hardly differs from hit to hit, or the loudness would jump about
            auto size = [] (const Tone& t) { return 10.0 * std::log10 ((t.c0 * t.c0 + t.c1 * t.c1) / std::max (t.d, 1e-3) + 1e-30); };
            double top1 = -400; for (const auto& t : tones) top1 = std::max (top1, size (t));
            for (auto& t : tones)
            {
                double spot = -400; for (const auto& u : tones) if (u.group == t.group) spot = std::max (spot, size (u));
                t.own = std::clamp (.1 + (top1 - spot) / 12.0, 0.0, 1.0);
            }
        }
        if (notes.size() > (size_t) kMaxNotes) notes.resize ((size_t) kMaxNotes);
        for (auto& n : notes) n.band = (int) std::clamp (std::round (3.0 * std::log2 (n.f / 25.0)), 0.0, kBands - 1.0);
        std::stable_sort (notes.begin(), notes.end(), [] (const Note& a, const Note& b) { return a.band != b.band ? a.band < b.band : a.d < b.d; });          // neighbours share a curve and end about together
        for (int i = 0; i < kBands; ++i) { eSlope[(size_t) i] = slopeOf (e[(size_t) i].data(), nk); soft.eSlope[(size_t) i] = slopeOf (soft.e[(size_t) i].data(), nk); }
        for (int k = 0; k < kKnots; ++k) moment (KT[(size_t) k], mj[(size_t) k], mv[(size_t) k]);
        moment (clickAt, clickJ, clickU);
        if (click)          // lined up by the peak it has as fitted: one with two peaks nearly the same height would jump about otherwise
        {
            std::array<float, ClickMaker::kLen> w;
            clickPeak = ClickMaker::get().make (clickDb.data(), w.data());
        }
    }
};

//==============================================================================
// The handles, in plain units. What the recipe was fitted to = the defaults.
struct Knobs
{
    double tune = 0, size = 0;            // semitones
    double ring = 1, bend = 1;            // times
    double beater = 0;                    // -1 felt ... 1 hard plastic
    double noise = 0, tone = 0;           // dB; -30 and below = none
    double dynamics = 1, variation = 1;   // times
    double clip = 0;                      // 0 = no ceiling; above: how far into it, 6 = a normal hit just touches it
    double crunch = 0;                    // 0 = off, 50 = the sample's own sampler (or a typical one), 100 = four times coarser

    double wires = 0;                     // dB; -30 = off
    double decay = 1, gate = -1, release = .1, rattle = 1;          // gate in s, below 0 = never
    double choke = .4, crack = .5, slide = 0, click = 0;
    int square = 0;
    bool follow = true;                   // the pitch drop follows the strength
    bool sampler = true;                  // a lower note is longer too
    double range = 21;                    // dB from the softest to the hardest hit
};

//==============================================================================
// Clipping and crunch, the last thing a hit goes through.
class Finish
{
public:
    void start (bool on, double driveDb, double topLevel, double samplerRate, double samplerBits, double d, double fs)
    {
        active = on;
        if (! on) return;
        top = (float) topLevel; gain = (float) std::pow (10.0, driveDb / 20.0);
        held = samplerRate > 0;
        prev = cur = last = 0; next = 0; n = 0; hx = hy = 0; hp = (float) std::exp (-2.0 * kPi * 5.0 / fs);
        if (held)
        {
            q = samplerRate; step = fs / q;
            e0 = top / (float) std::pow (2.0, samplerBits - 1.0) * (float) std::min (1.0, std::pow (10.0, d / 20.0));
            seg = std::max (1, (int) (.018 * q / kSegs));
            segs.fill (0); segPos = segN = 0; env = most = 0; envK = (float) std::exp (-1.0 / (.006 * q));
            lowpass = .47 * q < .45 * fs;
            if (lowpass) design (.46 * q / fs);
            else for (auto& s : sos) s = {};
        }
        else { up.fill (0); down.fill (0); upPos = downPos = 0; }
    }

    bool isActive() const { return active; }

    void process (float* y, int num)
    {
        if (! active) return;
        if (held) for (int i = 0; i < num; ++i) y[i] = dc (sampler (y[i] * gain));
        else      for (int i = 0; i < num; ++i) y[i] = dc (ceiling (y[i] * gain));
    }

private:
    static constexpr int kSegs = 8, kTaps = 128, kPhase = kTaps / 4;
    struct Section { float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0; };
    bool active = false, held = false, lowpass = false;
    float top = .5f, gain = 1, e0 = 0, prev = 0, cur = 0, last = 0, hx = 0, hy = 0, hp = 0, env = 0, most = 0, envK = 0;
    double q = 0, step = 1, next = 0;
    int n = 0, seg = 1, segPos = 0, segN = 0, upPos = 0, downPos = 0;
    std::array<float, kSegs> segs {};
    std::array<Section, 4> sos {};
    std::array<float, 2 * kPhase> up {};
    std::array<float, 2 * kTaps> down {};

    float clip (float v) const
    {
        const float a = std::abs (v) / top;
        if (a < .6f) return v;
        const float a2 = a * a, a4 = a2 * a2, a16 = a4 * a4 * a4 * a4;
        return v / std::exp (.05f * std::log1p (a16 * a4));
    }

    float dc (float x) { hy = hp * (hy + x - hx); hx = x; return hy; }

    // An old sampler: a new value only so often, the ceiling, and few bits. Its steps get finer as
    // the sound fades; at one size their fizz would still be there when the sound is long gone.
    float sampler (float x)
    {
        if (lowpass)
            for (auto& s : sos) { const float o = s.b0 * x + s.z1; s.z1 = s.b1 * x - s.a1 * o + s.z2; s.z2 = s.b2 * x - s.a2 * o; x = o; }
        prev = cur; cur = x;
        float out = last;
        while (next <= (double) n)
        {
            const float back = (float) ((double) n - next);          // how long ago the new value began, in samples
            const float v = quantise (clip (cur + (prev - cur) * std::min (1.0f, back)));
            out += (v - out) * std::clamp (back, 0.0f, 1.0f);
            last = v; next += step;
            if (back <= 0) out = v;
        }
        ++n;
        return out;
    }

    float quantise (float v)
    {
        auto& s = segs[(size_t) segPos];
        s = std::max (s, std::abs (v));
        float m = 0;
        for (float w : segs) m = std::max (m, w);
        if (++segN >= seg) { segN = 0; segPos = (segPos + 1) % kSegs; segs[(size_t) segPos] = 0; }
        env = m > env ? m : m + (env - m) * envK;
        most = std::max (most, env);
        const float e = std::max (e0 * env / (most + 1e-12f), 1e-9f);
        return std::round (v / e) * e;
    }

    // Steep low-pass (8 poles, elliptic) in front of the sampler. Quick: hardly any delay.
    void design (double fc)
    {
        const auto& P = prototype();
        const double w = 2.0 * std::tan (kPi * std::min (fc, .49));
        for (int i = 0; i < 4; ++i)
        {
            // s^2 + (w/Q) s + w^2 below, s^2 + wz^2 above, bilinear
            const double re = P[(size_t) i][0] * w, im = P[(size_t) i][1] * w, wz = P[(size_t) i][2] * w;
            const double A = re * re + im * im, B = -2.0 * re, c = 2.0, c2 = c * c, k = A / (wz * wz);
            const double a0 = c2 + B * c + A;
            sos[(size_t) i] = {};
            sos[(size_t) i].b0 = (float) (k * (c2 + wz * wz) / a0);
            sos[(size_t) i].b1 = (float) (k * 2.0 * (wz * wz - c2) / a0);
            sos[(size_t) i].b2 = sos[(size_t) i].b0;
            sos[(size_t) i].a1 = (float) (2.0 * (A - c2) / a0);
            sos[(size_t) i].a2 = (float) ((c2 - B * c + A) / a0);
        }
    }

    // scipy.signal.ellipap(8, .3, 70): pole (re, im) and zero of each pair, edge at 1
    static const std::array<std::array<double, 3>, 4>& prototype()
    {
        static const std::array<std::array<double, 3>, 4> p { { { -0.31835984, 0.27106382, 4.93079662 }, { -0.20790880, 0.69643502, 1.86721297 },
                                                                { -0.09837504, 0.92148945, 1.37447317 }, { -0.02735380, 1.00803959, 1.24041346 } } };
        return p;
    }

    // The ceiling on its own runs at four times the rate, or its edges would fold back as whistles.
    float ceiling (float x)
    {
        const auto& h = filter();
        upPos = (upPos + kPhase - 1) % kPhase;
        up[(size_t) upPos] = up[(size_t) (upPos + kPhase)] = x;
        for (int p = 0; p < 4; ++p)
        {
            float s = 0;
            const float* u = up.data() + upPos; const float* f = h.data() + p * kPhase;
            for (int i = 0; i < kPhase; ++i) s += u[i] * f[i];
            downPos = (downPos + kTaps - 1) % kTaps;
            down[(size_t) downPos] = down[(size_t) (downPos + kTaps)] = clip (4.0f * s);
        }
        float o = 0;
        const float* v = down.data() + downPos; const float* f = h.data() + kTaps;
        for (int i = 0; i < kTaps; ++i) o += v[i] * f[i];
        return o;
    }

    // Low-pass for that, minimum phase. First the four phases one after another, then the whole.
    static const std::array<float, 2 * kTaps>& filter()
    {
        static const auto table = []
        {
            constexpr int N = 4096;
            const FFT fft (N);
            std::vector<Cpx> z ((size_t) N, Cpx { 0, 0 });
            auto bessel = [] (double x) { double s = 1, t = 1; for (int k = 1; k < 40; ++k) { t *= (x / 2 / k) * (x / 2 / k); s += t; } return s; };
            for (int i = 0; i < kTaps; ++i)
            {
                const double t = i - (kTaps - 1) / 2.0, x = 2 * t / (kTaps - 1);
                z[(size_t) i].re = (float) (std::sin (kPi * t * .25) / (kPi * t) * bessel (7.0 * std::sqrt (std::max (0.0, 1 - x * x))) / bessel (7.0));
            }
            fft.run (z.data(), false);
            for (auto& c : z) c = { std::log (std::max (std::hypot (c.re, c.im), 1e-5f)) / N, 0 };
            fft.run (z.data(), true);
            for (int k = 0; k < N; ++k) { z[(size_t) k].im = 0; z[(size_t) k].re *= k == 0 || k == N / 2 ? 1.0f : k < N / 2 ? 2.0f : 0.0f; }
            fft.run (z.data(), false);
            for (auto& c : z) { const float m = std::exp (c.re) / N; c = { m * std::cos (c.im), m * std::sin (c.im) }; }
            fft.run (z.data(), true);
            double sum = 0;
            for (int i = 0; i < kTaps; ++i) sum += z[(size_t) i].re;
            std::array<float, 2 * kTaps> h {};
            for (int i = 0; i < kTaps; ++i)
            {
                const float v = (float) (z[(size_t) i].re / sum);
                h[(size_t) (kTaps + i)] = v;
                h[(size_t) ((i % 4) * kPhase + i / 4)] = v;
            }
            return h;
        }();
        return table;
    }

public:
    static void warmUp() { filter(); prototype(); }          // so the audio thread never builds them
};

//==============================================================================
class Voice
{
public:
    // Which parts to play; only the test changes this.
    enum Parts { kDrum = 1, kHiss = 2, kWires = 4, kClick = 8, kAll = 15 };

    bool active = false;
    int lane = 0;
    int64_t age = 0;

    void fadeOut (double seconds)
    {
        if (delay > 0) { active = false; return; }          // hasn't struck yet
        fadeStep = std::max (fadeStep, (float) (1.0 / std::max (1.0, seconds * fs)));
    }

    // strength: 0-100 %. note: semitones away from the drum's own pitch. wait: samples before the strike.
    // extraDb: plain volume on top.
    void start (const Recipe& r, const Knobs& k, double strength, double note, uint64_t seed, const NoiseBank& noiseBank,
                int laneIndex = 0, int wait = 0, int partsToPlay = kAll, double extraDb = 0)
    {
        bank = &noiseBank; fs = bank->fs; lane = laneIndex; age = 0; delay = wait; parts = partsToPlay;
        fade = 1; fadeStep = 0; pos = 0; have = used = 0; knot = 0;

        const double p = std::clamp (strength, 0.0, 100.0), d = .21 * (p - r.at);
        const double rate = k.sampler ? std::pow (2.0, note / 12.0) : 1.0;
        const double size = k.size + (k.sampler ? 0.0 : note), pitch = std::pow (2.0, (k.tune + size) / 12.0);
        h = rate / fs;
        const double beater = std::clamp (k.beater, -1.0, 1.0), strike = beater < 0 ? std::pow (4.0, -beater) : std::pow (3.0, -beater);
        const double ring = std::max (.05, k.ring), vary = k.variation;
        const double noise = k.noise <= -30 ? -200 : k.noise, tone = k.tone <= -30 ? -200 : k.tone;
        const int nT = (int) r.tones.size();
        const double softly = r.softly (p, k.dynamics);          // 0 = the hard hit it learned from, 1 = the soft one

        // All of the hit's chances are drawn first and always in the same order, so that
        // turning a knob doesn't deal new ones.
        Rng rng (Rng::mix (seed ^ 0x5bd1e9955bd1e995ull));
        std::array<double, kPatterns> zp; for (auto& z : zp) z = rng.normal();
        const double zTau = rng.normal(), zOn = rng.normal(), zDeep = rng.normal(), zPhase = rng.normal(), zLong = rng.normal();
        std::array<double, kMaxTones> zg; for (int i = 0; i < std::min (r.groups, kMaxTones); ++i) zg[(size_t) i] = rng.normal();
        for (int b = 0; b < 2 * kBands; ++b)
        {
            noisePos[b] = (int) (rng.next() % (uint64_t) bank->size);
            noiseSign[b] = (rng.next() & 1) ? 1.0f : -1.0f;
        }

        // --- the strike -------------------------------------------------------
        const double own = r.tau * strike;
        tau = own * std::pow (10.0, -d / 120.0) * std::exp (.05 * vary * zTau);          // contact time ~ force^(-1/6), Hertz
        const double pushGain = std::exp (1.0) * own / tau * std::pow (10.0, d / 20.0) / strike;
        p0 = (float) (r.push0 * pushGain); p1 = (float) (r.push1 * pushGain);
        auto felt = [&] (double f)          // a softer beater swallows more the higher it gets
        {
            if (strike == 1.0) return 0.0;
            const double contact = r.rings() ? 6.0e-5 : r.tau;          // a hat's notes begin at once, so its file says nothing about the stick
            const double v = strike > 1 ? reach (f, contact * (strike - 1) / 2) : reach (f, contact * strike) / reach (f, contact);
            return std::clamp (20.0 * std::log10 (v), -60.0, 16.0);
        };

        // --- what this strength and this hit change (dB by pitch and moment) --------
        Table all, still, wiry;
        const double toneD = k.dynamics * r.felt (d);
        const double f0 = r.wires ? r.f0 * pitch : r.strongest * pitch;
        for (int f = 0; f < kFreqs; ++f)
        {
            const double steady = r.wires ? 1.0 - ramp (std::log2 (freq (f) / f0)) : 0.0;          // a snare's main note varies least
            for (int m = 0; m < kMoments; ++m)
            {
                double pat = 0;
                for (int j = 0; j < kPatterns; ++j) pat += (r.snare ? tame (zp[(size_t) j]) : zp[(size_t) j]) * r.vary[(size_t) j][(size_t) f][(size_t) m];
                all[(size_t) f][(size_t) m] = toneD * r.slope[(size_t) f][(size_t) m] + vary * pat;
                still[(size_t) f][(size_t) m] = all[(size_t) f][(size_t) m] - steady * vary * pat;
            }
            wiry[(size_t) f] = all[(size_t) f]; wiry[(size_t) f][0] = wiry[(size_t) f][1];          // the wires' story starts when they do
        }
        std::array<std::array<float, kKnots>, kFreqs> allK, stillK, wiryK;
        for (int f = 0; f < kFreqs; ++f)
            for (int i = 0; i < kKnots; ++i)
            {
                const auto j = (size_t) r.mj[(size_t) i]; const double v = r.mv[(size_t) i];
                allK[(size_t) f][(size_t) i]   = (float) lerp (all[(size_t) f][j], all[(size_t) f][j + 1], v);
                stillK[(size_t) f][(size_t) i] = (float) lerp (still[(size_t) f][j], still[(size_t) f][j + 1], v);
                wiryK[(size_t) f][(size_t) i]  = (float) lerp (wiry[(size_t) f][j], wiry[(size_t) f][j + 1], v);
            }

        // --- time curves shared by all rows ---------------------------------------
        const bool w = r.wires;
        const double x = w ? k.crack * (topOf (p) - topOf (r.at)) : 0.0, longer = std::pow (10.0, .0106 * x);
        const bool off = w && k.wires <= -30.0;
        std::array<int, kKnots> at; std::array<double, kKnots> aw, past, started, dip, late;
        for (int i = 0; i < kKnots; ++i)
        {
            const double t = KT[(size_t) i], t1 = t < .015 ? t : .015 + (t - .015) / ring;
            find (t1, r.nk, at[(size_t) i], aw[(size_t) i]); past[(size_t) i] = std::max (t1 - r.dur, 0.0); warped[(size_t) i] = t1;
            started[(size_t) i] = smooth ((t - r.on) / .006 + .5);
            dip[(size_t) i] = .75 * (1.0 - smooth ((std::max (t, r.on) - .035) / .045));
            late[(size_t) i] = smooth ((t - .02) / .08);
        }
        auto curve = [&] (const Row& g, int i) { return lerp (g[(size_t) at[(size_t) i]], g[(size_t) at[(size_t) i] + 1], aw[(size_t) i]); };
        auto chokes = [&] (double f, int i)          // what the ring loses on top on soft hits, dB per dB
        {
            if (f <= .8 * f0) return 0.0;
            const double up = smooth ((std::log2 (f / f0) - .12) / .25), t = late[(size_t) i];
            return up * (.2 + .25 * t) + (1.0 - up) * .15 * t;
        };

        // --- the noise: bands as the host hears them; the recipe is read at the matching place ----
        const double octaves = std::log2 (rate), shift = size / 4.0 + 3.0 * octaves;
        std::array<Row, kBands> rest, wire;
        std::array<double, kBands> vf, wireOwn;
        std::array<std::array<float, kKnots>, kBands> baseR, baseW;
        for (int b = 0; b < kBands; ++b)
            for (int i = 0; i < kKnots; ++i)
            {
                baseR[(size_t) b][(size_t) i] = (float) (curve (r.e[(size_t) b], i) + std::min (r.eSlope[(size_t) b], -120.0) * past[(size_t) i]);
                if (softly > 0) baseR[(size_t) b][(size_t) i] = (float) lerp ((double) baseR[(size_t) b][(size_t) i], curve (r.soft.e[(size_t) b], i) + std::min (r.soft.eSlope[(size_t) b], -120.0) * past[(size_t) i], softly);
                if (w && ring != 1.0)          // the wires have a decay knob of their own
                {
                    int a; double v; find (KT[(size_t) i], r.nk, a, v);
                    baseW[(size_t) b][(size_t) i] = (float) (lerp (r.e[(size_t) b][(size_t) a], r.e[(size_t) b][(size_t) a + 1], v)
                                                             + std::min (r.eSlope[(size_t) b], -120.0) * std::max (KT[(size_t) i] - r.dur, 0.0));
                }
                else baseW[(size_t) b][(size_t) i] = baseR[(size_t) b][(size_t) i];
            }
        std::array<Row, kBands> wireBase;          // the wires' own curves, before strength
        std::array<double, kBands> wireSlope {};
        for (int b = 0; b < kBands; ++b)
        {
            const double f = vf[(size_t) b] = bandHz (b) / rate; wireOwn[(size_t) b] = ownShare (f);
            const double place = b - shift, q = noise + felt (f) - 12.0 * std::max (0.0, b - 3.0 * octaves - (kBands - 1));
            const int j = (int) std::clamp (std::floor (place), 0.0, kBands - 2.0); const double u = std::clamp (place - j, 0.0, 1.0);
            auto pick = [&] (const std::array<Row, kBands>& a, int i) { return lerp (a[(size_t) j][(size_t) i], a[(size_t) j + 1][(size_t) i], u); };
            int fi; double fu; place13 (f, fi, fu);
            for (int i = 0; i < kKnots; ++i)
            {
                double v = pick (baseR, i) + q + d + lerp (allK[(size_t) fi][(size_t) i], allK[(size_t) fi + 1][(size_t) i], fu);
                if (r.click) v += pick (r.bed, i);
                if (w)
                {
                    v += d * k.choke * chokes (f, i) * (1.0 - wireOwn[(size_t) b]) + pick (r.crack, i);
                    if (x != 0)
                    {
                        const double o = wireOwn[(size_t) b], up = .85 / (1.0 + std::pow (2000.0 / f, 4.0));
                        v += x * up * (o + (1.0 - o) * (1.0 - started[(size_t) i]));
                    }
                    wireBase[(size_t) b][(size_t) i] = (float) (pick (baseW, i) + q);
                }
                rest[(size_t) b][(size_t) i] = (float) v;
            }
            if (w) wireSlope[(size_t) b] = std::min (Recipe::slopeOf (wireBase[(size_t) b].data(), kKnots), -120.0);
        }

        std::array<double, kKnots> squeeze {};
        if (w)
        {
            auto stretched = [&] (double l, auto&& use)          // the wires' curves with everything after their start drawn out l times
            {
                for (int i = 0; i < kKnots; ++i)
                {
                    const double t = KT[(size_t) i], t1 = t < r.on ? t : r.on + (t - r.on) / l, over = std::max (t1 - KT[kKnots - 1], 0.0);
                    int a; double v; find (t1, kKnots, a, v);
                    for (int b = 0; b < kBands; ++b)
                        use (b, i, lerp (wireBase[(size_t) b][(size_t) a], wireBase[(size_t) b][(size_t) a + 1], v) + wireSlope[(size_t) b] * over);
                }
            };
            auto shifted = [&] (const std::array<Row, kBands>& a, int b, int i)
            {
                const double place = b - shift; const int j = (int) std::clamp (std::floor (place), 0.0, kBands - 2.0);
                return lerp (a[(size_t) j][(size_t) i], a[(size_t) j + 1][(size_t) i], std::clamp (place - j, 0.0, 1.0));
            };
            if (k.decay != 1.0)          // one curve for all of the wires, so their colour stays
            {
                std::array<double, kKnots> a {}, z {};
                stretched (k.decay * longer, [&] (int b, int i, double v) { a[(size_t) i] += std::pow (10.0, (v + shifted (r.wire, b, i)) / 10.0) * wireOwn[(size_t) b]; });
                stretched (longer,           [&] (int b, int i, double v) { z[(size_t) i] += std::pow (10.0, (v + shifted (r.wire, b, i)) / 10.0) * wireOwn[(size_t) b]; });
                for (int i = 0; i < kKnots; ++i) squeeze[(size_t) i] = 10.0 * std::log10 ((a[(size_t) i] + 1e-30) / (z[(size_t) i] + 1e-30));
            }
            if (! off)
                stretched (longer * std::exp (.04 * vary * zLong), [&] (int b, int i, double v)
                {
                    int fi; double fu; place13 (vf[(size_t) b], fi, fu);
                    wire[(size_t) b][(size_t) i] = (float) (v + shifted (r.wire, b, i) + d + lerp (wiryK[(size_t) fi][(size_t) i], wiryK[(size_t) fi + 1][(size_t) i], fu)
                                                            - x * dip[(size_t) i] + k.wires + squeeze[(size_t) i]);
                });
        }

        // --- the tones -------------------------------------------------------------
        const double free = r.free;
        const double slideNow = k.slide * (std::pow (10.0, .1 * (d + .21 * (r.at - 100.0))) - std::pow (10.0, .021 * (r.at - 100.0)));
        const double level = k.wires <= -30 ? -35.0 : k.wires;
        lB = r.lB + std::log (std::max (k.bend, 1e-4)) + r.drop * std::log (10.0) * d * (k.follow ? 1.0 : 0.0); lk = std::exp (r.lk);
        for (int i = 0; i < kKnots; ++i) bendB[(size_t) i] = (float) curve (r.b, i);
        const double b0 = bendAt (0); q0 = b0; qNow = 0;
        nTones = 0; nSquare = 0;
        const double nyquist = .49 * fs / rate;
        double lowest = 1e9; for (const auto& t : r.tones) lowest = std::min (lowest, t.f * pitch);
        for (int n = 0; n < nT; ++n)
        {
            const auto& t = r.tones[(size_t) n];
            const double f = t.f * pitch; if (f > nyquist) continue;
            const int j = nTones;
            const double dd = 8.685889638065037 * t.d, o = w ? ownShare (f) : 0.0, away = std::log2 (f / f0);
            const double go = free * t.own * vary * tame (zg[(size_t) t.group]) * smooth (std::abs (away) / .4 - .25);
            const double base = 20.0 * std::log10 (std::hypot (t.c0, t.c1) + 1e-30) + tone + felt (t.f) + d + go;
            const double fall = std::min (t.slope - dd, -r.tail) + dd, up = .85 / (1.0 + std::pow (2000.0 / f, 4.0));
            const double qOn = off ? toneAt (t, dd, r.on, r.nk) : 0.0, nearF0 = off ? std::exp (-std::pow (away / .3, 4.0)) : 0.0;
            int fi; double fu; place13 (f, fi, fu);
            for (int i = 0; i < kKnots; ++i)
            {
                double v = base + curve (t.g, i) - dd * (warped[(size_t) i] - KT[(size_t) i]) + fall * past[(size_t) i]
                         + lerp (stillK[(size_t) fi][(size_t) i], stillK[(size_t) fi + 1][(size_t) i], fu);
                if (w)
                {
                    const double s = started[(size_t) i];
                    v += d * k.choke * chokes (f, i) + x * (up * (1.0 - s) - o * dip[(size_t) i] * s) + (level + squeeze[(size_t) i]) * o * s;
                    if (off) v += .7 * std::clamp (qOn - (curve (t.g, i) - dd * warped[(size_t) i] + fall * past[(size_t) i]), 0.0, 80.0) * s * nearF0;
                }
                toneK[(size_t) i][(size_t) j] = (float) v;
            }
            toneDd[(size_t) j] = (float) dd; toneOwn[(size_t) j] = (float) o; toneW[(size_t) j] = 2.0 * kPi * f; toneShare[(size_t) j] = t.share;
            toneGlide[(size_t) j] = slideNow == 0 ? 0.0 : slideNow * smooth ((std::log2 (f / (w ? f0 : lowest)) - .12) / .25);
            const double ph = std::atan2 (t.c1, t.c0) + 2.0 * kPi * f * t.share * b0 * 442.0 / kLabRate;
            re[(size_t) j] = (float) std::cos (ph); im[(size_t) j] = (float) std::sin (ph);
            ++nTones;
        }
        nSquare = std::min (k.square, nTones);          // the tones come strongest first
        for (int i = 0; i < kKnots; ++i)
            for (int b = 0; b < kBands; ++b) { noiseK[(size_t) i][(size_t) b] = rest[(size_t) b][(size_t) i]; noiseK[(size_t) i][(size_t) (kBands + b)] = w && ! off ? wire[(size_t) b][(size_t) i] : -300.0f; }

        // --- the notes of a hat ---------------------------------------------------------
        nGroups = 0; noteStep = -1;
        if (r.rings())
        {
            Rng deal (Rng::mix (seed ^ 0x9ae16a3b2f90404full));          // chances of their own, so other drums' hits stay as they were
            droop = lerp (r.droop, r.soft.droop, softly); noteRing = ring;
            for (int b = 0; b < kBands; ++b)
            {
                int fi; double fu; place13 (bandHz (b) * pitch, fi, fu); float most = -400;
                for (int i = 0; i < kKnots; ++i)
                {
                    const double own = curve (r.lift[(size_t) b], i);
                    const float v = (float) ((softly > 0 ? lerp (own, (double) curve (r.soft.lift[(size_t) b], i), softly) : own) + lerp (allK[(size_t) fi][(size_t) i], allK[(size_t) fi + 1][(size_t) i], fu));
                    liftK[(size_t) i][(size_t) b] = v; most = std::max (most, v);
                }
                liftMost[(size_t) b] = most;
            }
            int in = 8;
            for (const auto& n : r.notes)
            {
                const double z = tame (deal.normal()), u = 2.0 * deal.uniform() - 1.0, f = n.f * pitch;
                if (f > nyquist) continue;
                if (in == 8 || groups[(size_t) nGroups - 1].band != n.band) { auto& g = groups[(size_t) nGroups++]; g = {}; g.band = n.band; g.re = 1.0f; g.cr = 1.0f; in = 0; }
                auto& g = groups[(size_t) nGroups - 1];
                const double db = lerp (n.db, n.db2, softly) + tone + felt (n.f) + d + vary * r.noteSpread * z * std::clamp (std::log2 (n.f / 300.0) / 1.5, .2, 1.0);
                const double ph = n.phase + vary * r.noteTurn * kPi * u * std::clamp (std::log2 (n.f / 350.0), 0.0, 1.0), a = 2.0 * kPi * f * h;
                g.amp[in] = (float) std::exp (kDb * db); g.d[in] = (float) (softly > 0 ? n.d * std::pow (n.d2 / n.d, softly) : n.d);
                g.re[in] = (float) std::cos (ph); g.im[in] = (float) std::sin (ph); g.cr[in] = (float) std::cos (a); g.ci[in] = (float) std::sin (a);
                noteDb[(size_t) (nGroups - 1)][(size_t) in++] = (float) db;
            }
        }

        // --- the wires' gate and rattle ----------------------------------------------
        wiresOn = w; gate = w ? k.gate : -1; release = std::max (.005, k.release);
        onAt = r.on + 4e-4 * vary * zOn; settle = .087 * std::pow (10.0, .038 * (d + .21 * (r.at - 80.0)));
        deep = std::min (.95, r.depth * k.rattle * std::exp (.25 * vary * zDeep)); halfW = 2.0 * kPi * r.half * pitch; halfPh = r.phase + .2 * vary * zPhase;
        for (int b = 0; b < kBands; ++b)
        {
            swellK[(size_t) b] = bandHz (b) * (std::pow (2.0, 1.0 / 6.0) - std::pow (2.0, -1.0 / 6.0)) / .35;
            ownB[(size_t) b] = w ? (float) wireOwn[(size_t) b] : 0.0f; ownRoot[(size_t) b] = std::sqrt (ownB[(size_t) b]);
        }

        // --- the click ------------------------------------------------------------------
        clickLen = 0;
        if (r.click && k.click > -30.0 && (parts & kClick))
        {
            std::array<double, kClickBands> db;
            for (int i = 0; i < kClickBands; ++i)
            {
                const double f = clickHz (i), place = std::clamp (i - size / 6.0, 0.0, kClickBands - 1.0); const int j = std::min ((int) place, kClickBands - 2);
                int fi; double fu; place13 (f, fi, fu);
                auto then = [&] (int q) { return lerp (all[(size_t) q][(size_t) r.clickJ], all[(size_t) q][(size_t) r.clickJ + 1], r.clickU); };
                double v = lerp (r.clickDb[(size_t) j], r.clickDb[(size_t) j + 1], place - j) + d + lerp (then (fi), then (fi + 1), fu) + felt (f) + k.click;
                if (x != 0)
                {
                    const double o = ownShare (f), s = smooth ((r.clickAt - r.on) / .006 + .5), sag = .75 * (1.0 - smooth ((std::max (r.clickAt, r.on) - .035) / .045));
                    v += x * (.85 / (1.0 + std::pow (2000.0 / f, 4.0)) * (1.0 - s) - o * sag * s);
                }
                db[(size_t) i] = v;
            }
            ClickMaker::get().make (db.data(), clickWave.data());
            clickLen = ClickMaker::kLen; clickStart = std::lround (r.clickAt * kLabRate) - r.clickPeak;
        }

        // --- the finish and how loud it comes out -----------------------------------------
        const bool clipped = k.clip > 0, crunched = k.crunch > 0;
        const double drive = clipped ? k.clip - 6.0 : -6.0, top = r.top > 0 ? r.top : .5, coarse = std::pow (4.0, (k.crunch - 50.0) / 50.0);
        finish.start (clipped || crunched, clipped ? drive : 0.0, clipped ? top : 8.0 * top, crunched ? (r.rate > 0 ? r.rate : 11025.0) / coarse * rate : 0.0,
                      (r.bits > 0 ? r.bits : 8.0) - std::log2 (coarse) + (clipped ? 0.0 : 3.0), d, fs);
        out = (float) std::pow (10.0, (r.refLoud + k.range * (p / 100.0 - 1.0) - loudness (r, clipped ? drive : -6.0, p) + extraDb) / 20.0);

        // --- where each part ends: under -100 dB for good ------------------------------------
        endAt = 0;
        const float quiet = -100.0f - 20.0f * std::log10 (std::max (out, 1e-9f)) - (finish.isActive() ? (float) std::max (drive, 0.0) : 0.0f);
        auto lastLoud = [&] (auto&& value) { int i = kKnots - 1; while (i >= 0 && value (i) < quiet) --i; return i < 0 ? 0.0 : KT[(size_t) std::min (i + 1, kKnots - 1)]; };
        for (int j = 0; j < nTones; ++j)
        {
            toneEnd[(size_t) j] = lastLoud ([&] (int i) { return toneK[(size_t) i][(size_t) j] - toneDd[(size_t) j] * (float) KT[(size_t) i]; });
            endAt = std::max (endAt, toneEnd[(size_t) j]);
        }
        for (int j = 0; j < nGroups; ++j)
        {
            auto& g = groups[(size_t) j]; double end = 0;
            for (int i = 0; i < 8; ++i)
                if (g.d[i] > 0)
                {
                    const double over = noteDb[(size_t) j][(size_t) i] + liftMost[(size_t) g.band] - quiet, dd = 8.685889638065037 * g.d[i], c = -droop;
                    if (over > 0) end = std::max (end, c > 1e-6 ? 2.0 * over / (dd + std::sqrt (dd * dd + 4.0 * c * over)) : over / dd);
                }
            g.end = end < .015 ? end : .015 + (end - .015) * ring;
            endAt = std::max (endAt, g.end);
        }
        nNoise = 0;
        for (int b = 0; b < 2 * kBands; ++b)
        {
            if (! (parts & (b < kBands ? kHiss : kWires))) continue;
            const double e = lastLoud ([&] (int i) { return noiseK[(size_t) i][(size_t) b]; });
            if (e <= 0) continue;
            noiseEnd[(size_t) b] = e; noiseList[(size_t) nNoise++] = b; endAt = std::max (endAt, e);
        }
        endAt = std::max (endAt, .02);
        if (! (parts & kDrum)) { nTones = nGroups = 0; p0 = p1 = 0; }
        controls (0.0, true);
        active = true;
    }

    // Adds num samples to L and R.
    void render (float* L, float* R, int num, float gl, float gr)
    {
        age += num;
        for (int i = 0; i < num; ++i)
        {
            if (delay > 0) { --delay; continue; }
            if (used >= have)
            {
                if (fade <= 0 || pos * h > endAt) { active = false; return; }
                chunk();
            }
            const float v = buf[(size_t) used++] * fade;
            L[i] += v * gl;
            if (R != nullptr) R[i] += v * gr;
            if (fadeStep > 0) fade = std::max (0.0f, fade - fadeStep);
        }
    }

private:
    static constexpr int kChunk = 32;
    typedef float V8 __attribute__ ((ext_vector_type (8)));

    static double freq (int f) { return std::sqrt (kEdges[(size_t) f] * kEdges[(size_t) f + 1]); }
    static double ramp (double o) { return o <= -1 || o >= 1 ? 1.0 : std::abs (o) <= .5 ? .3 : .3 + 1.4 * (std::abs (o) - .5); }
    static double tame (double z) { return 1.7 * std::tanh (z / 1.7); }          // no real drum ever deals the rare extreme
    static double topOf (double p) { return .21 * 2.5 * softplus ((p - 76.0) / 2.5); }          // how far a strength reaches into the loudest hits
    static double ownShare (double f) { return 1.0 / (1.0 + std::pow (1250.0 / f, 8.0)); }       // how much of a pitch is the wires'

    static void place13 (double f, int& i, double& u)
    {
        static const auto L = [] { std::array<double, kFreqs> a; for (int j = 0; j < kFreqs; ++j) a[(size_t) j] = std::log (freq (j)); return a; }();
        const double x = std::log (std::max (f, 1.0));
        i = 0;
        while (i < kFreqs - 2 && x > L[(size_t) i + 1]) ++i;
        u = std::clamp ((x - L[(size_t) i]) / (L[(size_t) i + 1] - L[(size_t) i]), 0.0, 1.0);
    }

    static double knotLog (int k)
    {
        static const auto L = [] { std::array<double, kKnots> a; for (int j = 0; j < kKnots; ++j) a[(size_t) j] = std::log (KT[(size_t) j] + kX0); return a; }();
        return L[(size_t) k];
    }

    static void find (double t, int nk, int& i, double& w)          // between which knots, straight lines over log time
    {
        i = 0;
        while (i < nk - 2 && t > KT[(size_t) i + 1]) ++i;
        w = std::clamp ((std::log (std::max (t, 0.0) + kX0) - knotLog (i)) / (knotLog (i + 1) - knotLog (i)), 0.0, 1.0);
    }

    static double toneAt (const Recipe::Tone& t, double dd, double when, int nk)
    {
        int i; double w; find (when, nk, i, w);
        return lerp (t.g[(size_t) i] - dd * KT[(size_t) i], t.g[(size_t) i + 1] - dd * KT[(size_t) i + 1], (when - KT[(size_t) i]) / (KT[(size_t) i + 1] - KT[(size_t) i]));
    }

    static double loudness (const Recipe& r, double drive, double p)
    {
        const double a = std::clamp ((drive + 6.0) / 6.0, 0.0, kDrives - 1.0), b = std::clamp (p / 10.0, 0.0, kStrengths - 1.0);
        const int i = std::min ((int) a, kDrives - 2), j = std::min ((int) b, kStrengths - 2);
        auto at = [&] (int q) { return lerp (r.loud[(size_t) q][(size_t) j], r.loud[(size_t) q][(size_t) j + 1], b - j); };
        return lerp (at (i), at (i + 1), a - i);
    }

    double bendAt (double t) const          // how much higher the pitch is, as a share: highest at the strike
    {
        int i; double w; find (t, kKnots, i, w);
        return std::sqrt (1.0 + std::exp (lB - lk * t + lerp (bendB[(size_t) i], bendB[(size_t) i + 1], w))) - 1.0;
    }

    double shut (double t) const { return gate < 0 ? 0.0 : -std::min (3.2 * softplus ((t - gate) / (.08 * release)), 90.0); }

    // Volume of every part at the moment t.
    void controls (double t, bool first)
    {
        while (knot < kKnots - 2 && t > KT[(size_t) knot + 1]) ++knot;
        const float w = (float) std::clamp ((std::log (t + kX0) - knotLog (knot)) / (knotLog (knot + 1) - knotLog (knot)), 0.0, 1.0);
        const float closed = (float) shut (t), tf = (float) t;
        const auto& A = toneK[(size_t) knot]; const auto& B = toneK[(size_t) knot + 1];
        for (int j = 0; j < nTones; ++j)
        {
            const float v = std::exp (kDb * (A[(size_t) j] + (B[(size_t) j] - A[(size_t) j]) * w - toneDd[(size_t) j] * tf + toneOwn[(size_t) j] * closed));
            if (first) amp[(size_t) j] = v;
            ampTo[(size_t) j] = v;
        }
        if (nGroups > 0)
        {
            const double tw = t < .015 ? t : .015 + (t - .015) / noteRing; const float bow = (float) (droop * tw * tw);
            const auto& P = liftK[(size_t) knot]; const auto& Q = liftK[(size_t) knot + 1];
            for (int b = 0; b < kBands; ++b)
            {
                const float v = std::exp (kDb * (P[(size_t) b] + (Q[(size_t) b] - P[(size_t) b]) * w + bow));
                liftNow[(size_t) b] = first ? v : liftTo[(size_t) b]; liftTo[(size_t) b] = v;
            }
        }
        float g1 = 0, share = 0;
        if (wiresOn)
        {
            share = (float) smooth ((t - onAt) / .002 + .5);
            const double m = deep / (1.0 + std::pow (t / settle, 8.0));
            g1 = (float) (std::sqrt (share * (1.0 + m * std::cos (halfW * t + halfPh))) * std::pow (10.0, closed / 20.0));
        }
        const auto& C = noiseK[(size_t) knot]; const auto& D = noiseK[(size_t) knot + 1];
        const float real = (float) (pos / fs);
        for (int n = 0; n < nNoise; ++n)
        {
            const int i = noiseList[(size_t) n], b = i % kBands;
            float v = std::exp (kDb * (C[(size_t) i] + (D[(size_t) i] - C[(size_t) i]) * w)) * noiseSign[i];
            if (const float s = real * (float) swellK[(size_t) b]; s < 16.0f) v *= 1.0f - std::exp (-s);          // a deep band can't start at once
            v *= i < kBands ? std::sqrt (std::max (0.0f, 1.0f - ownB[(size_t) b] * share)) : ownRoot[(size_t) b] * g1;
            if (first) noiseAmp[(size_t) i] = v;
            noiseTo[(size_t) i] = v;
        }
    }

    void chunk()
    {
        const int N = pos < 512 ? 8 : pos < 2048 ? 16 : kChunk;
        const double t0 = pos * h, t1 = (pos + N) * h, dt = t1 - t0;
        for (int j = nTones; --j >= 0;) if (t0 > toneEnd[(size_t) j]) dropTone (j);
        for (int j = nGroups; --j >= 0;) if (t0 > groups[(size_t) j].end) groups[(size_t) j] = groups[(size_t) --nGroups];
        for (int n = nNoise; --n >= 0;) if (t0 > noiseEnd[(size_t) noiseList[(size_t) n]]) noiseList[(size_t) n] = noiseList[(size_t) --nNoise];
        const int64_t from = pos;
        pos += N;
        controls (t1, false);

        buf.fill (0);
        const float inv = 1.0f / (float) N;

        // tones: every one turns by the angle that takes it exactly to its phase at t1
        const double bm = bendAt (.5 * (t0 + t1)), be = bendAt (t1), dQ = dt * (q0 + 4.0 * bm + be) / 6.0 + (be - q0) * .5 / kLabRate;
        const double dG = (std::exp (-12.0 * t0) - std::exp (-12.0 * t1)) / 12.0;
        q0 = be;
        for (int j = 0; j < nTones; ++j)
        {
            const float a = (float) (toneW[(size_t) j] * (dt + toneShare[(size_t) j] * dQ + toneGlide[(size_t) j] * dG) * inv);
            if (a > 3.0f) { ampTo[(size_t) j] = 0; }
            cr[(size_t) j] = std::cos (a); ci[(size_t) j] = std::sin (a); dAmp[(size_t) j] = (ampTo[(size_t) j] - amp[(size_t) j]) * inv;
        }

        float strikeUp[kChunk], strikePush[kChunk];
        const double dx = h / tau, x0 = t0 / tau;
        if (x0 < 40.0)
        {
            double ex = std::exp (-x0); const double k = std::exp (-dx);
            for (int i = 0; i < N; ++i)
            {
                const double x = x0 + i * dx;
                strikeUp[i] = (float) (1.0 - ex * (1.0 + x)); strikePush[i] = (float) (ex * (p0 * x + p1 * (1.0 - x)));
                ex *= k;
            }
        }
        else for (int i = 0; i < N; ++i) { strikeUp[i] = 1.0f; strikePush[i] = 0.0f; }

        V8 sum[kChunk];
        for (int i = 0; i < N; ++i) sum[i] = 0.0f;
        for (int j = nSquare; j < nTones && j % 8; ++j) scalarTone (j, N, sum, false);
        for (int j = 0; j < nSquare; ++j) scalarTone (j, N, sum, true);
        for (int j = (nSquare + 7) / 8 * 8; j < nTones; j += 8)
        {
            const int lanes8 = std::min (8, nTones - j);
            if (lanes8 < 8) for (int q = nTones; q < j + 8; ++q) { amp[(size_t) q] = dAmp[(size_t) q] = ampTo[(size_t) q] = 0; re[(size_t) q] = 1; im[(size_t) q] = 0; cr[(size_t) q] = 1; ci[(size_t) q] = 0; }
            V8 a = load (amp, j), da = load (dAmp, j), x = load (re, j), y = load (im, j), c = load (cr, j), s = load (ci, j);
            for (int i = 0; i < N; ++i) { sum[i] += x * a; a += da; const V8 nx = x * c - y * s; y = x * s + y * c; x = nx; }
            const V8 fix = 1.5f - .5f * (x * x + y * y);
            store (re, j, x * fix); store (im, j, y * fix);
        }
        std::copy (ampTo.begin(), ampTo.begin() + nTones, amp.begin());

        if (nGroups > 0)          // a hat's notes, eight at a time
        {
            if (const double step = dt * (t0 < .015 ? 1.0 : 1.0 / noteRing); step != noteStep)          // how far they fade in one go; changes a few times per hit
            {
                noteStep = step;
                for (int j = 0; j < nGroups; ++j) for (int i = 0; i < 8; ++i) groups[(size_t) j].fall[i] = std::exp (-groups[(size_t) j].d[i] * (float) step);
            }
            for (int j = 0; j < nGroups; ++j)
            {
                auto& g = groups[(size_t) j];
                const V8 to = g.amp * g.fall, c = g.cr, s = g.ci;
                V8 a = g.amp * liftNow[(size_t) g.band], x = g.re, y = g.im; const V8 da = (to * liftTo[(size_t) g.band] - a) * inv;
                for (int i = 0; i < N; ++i) { sum[i] += x * a; a += da; const V8 nx = x * c - y * s; y = x * s + y * c; x = nx; }
                const V8 fix = 1.5f - .5f * (x * x + y * y);
                g.re = x * fix; g.im = y * fix; g.amp = to;
            }
        }
        for (int i = 0; i < N; ++i)
        {
            const V8 v = sum[i];
            buf[(size_t) i] = (v[0] + v[1] + v[2] + v[3] + v[4] + v[5] + v[6] + v[7]) * strikeUp[i] + strikePush[i];
        }

        if (clickLen > 0) addClick (from, N);

        for (int n = 0; n < nNoise; ++n)
        {
            const int b = noiseList[(size_t) n];
            const float* s = bank->band[(size_t) (b % kBands)].data() + noisePos[b];
            const float g = noiseAmp[(size_t) b], dg = (noiseTo[(size_t) b] - g) * inv;
            static constexpr float kRamp[kChunk] = { 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31 };
            for (int i = 0; i < N; ++i) buf[(size_t) i] += s[i] * (g + dg * kRamp[i]);
            noiseAmp[(size_t) b] = noiseTo[(size_t) b];
            noisePos[b] = (noisePos[b] + N) & (bank->size - 1);
        }

        finish.process (buf.data(), N);
        for (int i = 0; i < N; ++i) buf[(size_t) i] *= out;
        have = N; used = 0;
    }

    static V8 load (const std::array<float, kMaxTones + 8>& a, int j) { V8 v; std::memcpy (&v, a.data() + j, sizeof (V8)); return v; }
    static void store (std::array<float, kMaxTones + 8>& a, int j, V8 v) { std::memcpy (a.data() + j, &v, sizeof (V8)); }

    void scalarTone (int j, int N, V8* sum, bool square)
    {
        float a = amp[(size_t) j], x = re[(size_t) j], y = im[(size_t) j];
        const float c = cr[(size_t) j], s = ci[(size_t) j], da = dAmp[(size_t) j];
        for (int i = 0; i < N; ++i)
        {
            sum[i][0] += a * (square ? .8f * std::tanh (5.0f * x) : x);
            a += da; const float nx = x * c - y * s; y = x * s + y * c; x = nx;
        }
        const float fix = 1.5f - .5f * (x * x + y * y);
        re[(size_t) j] = x * fix; im[(size_t) j] = y * fix;
    }

    void dropTone (int j)
    {
        if (j < nSquare) return;          // these keep their place
        const auto a = (size_t) j, z = (size_t) --nTones;
        if (a == z) return;
        for (int i = knot; i < kKnots; ++i) toneK[(size_t) i][a] = toneK[(size_t) i][z];
        toneDd[a] = toneDd[z]; toneOwn[a] = toneOwn[z]; toneW[a] = toneW[z]; toneShare[a] = toneShare[z]; toneGlide[a] = toneGlide[z]; toneEnd[a] = toneEnd[z];
        re[a] = re[z]; im[a] = im[z]; amp[a] = amp[z];
    }

    void addClick (int64_t from, int N)          // the pulse is stored at the lab's rate, and read at any other with a short sinc
    {
        constexpr int H = 12;
        const double inc = h * kLabRate;
        for (int i = 0; i < N; ++i)
        {
            const double x = (double) (from + i) * inc - (double) clickStart;
            if (x < -H) continue;
            if (x > clickLen + H) { clickLen = 0; return; }
            const int k0 = (int) std::floor (x); const double u = x - k0;
            if (u < 1e-6 || u > 1.0 - 1e-6) { const int k = (int) std::lround (x); if (k >= 0 && k < clickLen) buf[(size_t) i] += clickWave[(size_t) k]; continue; }
            double v = 0; const double sn = std::sin (kPi * u) / kPi;
            for (int k = 1 - H; k <= H; ++k)
                if (const int q = k0 + k; q >= 0 && q < clickLen) { const double z = u - k; v += clickWave[(size_t) q] * ((k & 1) ? -sn : sn) / z * (.5 + .5 * std::cos (kPi * z / (H + 1))); }
            buf[(size_t) i] += (float) v;
        }
    }

    const NoiseBank* bank = nullptr;
    double fs = 48000, h = 1.0 / 48000, endAt = 1;
    int64_t pos = 0;
    int delay = 0, parts = kAll, have = 0, used = 0, knot = 0;
    float fade = 1, fadeStep = 0, out = 1;
    std::array<float, kChunk> buf {};

    double tau = .001, lB = 0, lk = 1, q0 = 0, qNow = 0;
    float p0 = 0, p1 = 0;
    Row bendB {};
    std::array<double, kKnots> warped {};

    int nTones = 0, nSquare = 0, nNoise = 0;
    std::array<std::array<float, kMaxTones + 8>, kKnots> toneK {};
    alignas (32) std::array<float, kMaxTones + 8> re {}, im {}, cr {}, ci {}, amp {}, ampTo {}, dAmp {}, toneDd {}, toneOwn {};
    std::array<double, kMaxTones + 8> toneW {}, toneShare {}, toneGlide {}, toneEnd {};

    struct NoteGroup { V8 amp, re, im, cr, ci, d, fall; double end; int band; };          // eight notes of one band
    static constexpr int kGroups = kMaxNotes / 8 + kBands;
    std::array<NoteGroup, kGroups> groups {};
    std::array<std::array<float, 8>, kGroups> noteDb {};
    int nGroups = 0;
    double noteStep = -1, noteRing = 1, droop = 0;
    std::array<std::array<float, kBands>, kKnots> liftK {};
    std::array<float, kBands> liftMost {}, liftNow {}, liftTo {};

    std::array<std::array<float, 2 * kBands>, kKnots> noiseK {};
    std::array<float, 2 * kBands> noiseAmp {}, noiseTo {};
    std::array<double, 2 * kBands> noiseEnd {};
    std::array<int, 2 * kBands> noiseList {};
    int noisePos[2 * kBands] {};
    float noiseSign[2 * kBands] {};
    std::array<double, kBands> swellK {};
    std::array<float, kBands> ownB {}, ownRoot {};
    bool wiresOn = false;
    double gate = -1, release = .1, onAt = 0, settle = .1, deep = 0, halfW = 0, halfPh = 0;

    std::array<float, ClickMaker::kLen> clickWave {};
    int clickLen = 0; long clickStart = 0;
    Finish finish;
};

//==============================================================================
// All drum lanes share these voices.
class Player
{
public:
    static constexpr int kVoices = 32;

    void prepare (double sampleRate) { bank = NoiseBank::get (sampleRate); ClickMaker::get(); Finish::warmUp(); fs = sampleRate; allOff(); }
    void allOff() { for (auto& v : voices) v.active = false; }
    void stopLane (int lane) { for (auto& v : voices) if (v.lane == lane) v.active = false; }
    void releaseLane (int lane, double seconds) { for (auto& v : voices) if (v.active && v.lane == lane) v.fadeOut (seconds); }

    // overlap: earlier hits ring on under the new one. Otherwise it cuts them off, as on a tracker channel.
    // flat: strength only sets the volume; the drum is always hit as hard as the hit it was made from.
    void trigger (int lane, const Recipe& r, const Knobs& k, double strength, double note, uint64_t seed, int strikes, double spread, bool overlap, bool flat)
    {
        if (bank == nullptr) return;
        if (! overlap) releaseLane (lane, .003);
        for (int i = 0; i < std::max (1, strikes); ++i)
        {
            Voice* free = nullptr;
            for (auto& v : voices) if (! v.active) { free = &v; break; }
            if (free == nullptr) { free = &voices[0]; for (auto& v : voices) if (v.age > free->age) free = &v; }
            free->start (r, k, flat ? r.at : strength, note, Rng::mix (seed + (uint64_t) i * 0x632be59bd9b4e019ull), *bank, lane,
                         (int) std::lround (i * spread * fs), Voice::kAll, flat ? k.range * (strength - r.at) / 100.0 : 0.0);
        }
    }

    // outs: for every lane its L and R (may be null) and their gains gl and gr.
    template <typename Out>
    void render (const Out* outs, int start, int num)
    {
        if (num <= 0) return;
        for (auto& v : voices)
            if (v.active)
            {
                const auto& o = outs[v.lane];
                v.render (o.L + start, o.R != nullptr ? o.R + start : nullptr, num, o.gl, o.gr);
            }
    }

    int playing() const { int n = 0; for (auto& v : voices) n += v.active; return n; }

private:
    std::shared_ptr<const NoiseBank> bank;
    std::array<Voice, kVoices> voices;
    double fs = 48000;
};
} // namespace pt::drum
