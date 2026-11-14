#pragma once

// A small synthesized drum kit, used when no samples are loaded. Each sound is
// rendered once into a mono buffer at 48 kHz and then played like any sample.

#include <JuceHeader.h>
#include <cmath>

namespace pt::kit
{
constexpr double kRate = 48000.0;
constexpr int    kNumSounds = 8;     // the default kit, one per lane
constexpr int    kNumBuiltIns = 9;   // plus extras that only appear in the lane menu

inline const char* soundName (int i)
{
    static const char* n[] = { "Kick", "Snare", "Clap", "Closed Hat", "Open Hat", "Low Tom", "High Tom", "Crash",
                               "Kick (old, ringy)" };
    return n[juce::jlimit (0, kNumBuiltIns - 1, i)];
}

inline int defaultMidiNote (int lane)   // General MIDI drum notes
{
    static const int n[] = { 36, 38, 39, 42, 46, 45, 50, 49 };
    return lane < kNumSounds ? n[lane] : 60 + lane;
}

inline int defaultChokeGroup (int lane) { return (lane == 3 || lane == 4) ? 1 : 0; }  // hats choke each other

namespace detail
{
    inline void normalise (juce::AudioBuffer<float>& b, float peak)
    {
        const float m = b.getMagnitude (0, b.getNumSamples());
        if (m > 0.0f) b.applyGain (peak / m);
        // 2 ms fade-out so nothing clicks at the end
        const int fade = juce::jmin (b.getNumSamples(), (int) (0.002 * kRate));
        b.applyGainRamp (b.getNumSamples() - fade, fade, 1.0f, 0.0f);
    }

    // Six detuned square waves: the classic analog-machine metal sound.
    inline float metal (double t)
    {
        static const double f[] = { 205.3, 304.4, 369.6, 522.7, 540.0, 800.0 };
        float s = 0.0f;
        for (double fr : f)
            s += std::fmod (t * fr * 1.6, 1.0) < 0.5 ? 1.0f : -1.0f;
        return s / 6.0f;
    }

    inline juce::AudioBuffer<float> make (double seconds) { juce::AudioBuffer<float> b (1, (int) (seconds * kRate)); b.clear(); return b; }

    // Thump kick: fast pitch drop and a short body so it hits instead of ringing,
    // a low noise "thud" for weight and a sharper beater click on top.
    inline juce::AudioBuffer<float> kickThump()
    {
        auto b = make (0.35); auto* d = b.getWritePointer (0);
        juce::Random rng (11);
        juce::IIRFilter thudLp, clickHp;
        thudLp.setCoefficients (juce::IIRCoefficients::makeLowPass (kRate, 180.0));
        clickHp.setCoefficients (juce::IIRCoefficients::makeHighPass (kRate, 2500.0));
        double ph = 0.0;
        for (int i = 0; i < b.getNumSamples(); ++i)
        {
            const double t = i / kRate;
            const double f = 52.0 + 190.0 * std::exp (-t / 0.018);
            ph += juce::MathConstants<double>::twoPi * f / kRate;
            // body: quick swell then fast decay, with only a short low tail
            const double env = 0.8 * std::exp (-t / 0.055) + 0.2 * std::exp (-t / 0.12);
            double s = std::sin (ph) * env;
            const float n = rng.nextFloat() * 2.0f - 1.0f;
            s += 2.5 * thudLp.processSingleSampleRaw (n) * std::exp (-t / 0.025);
            s += 0.5 * clickHp.processSingleSampleRaw (n) * std::exp (-t / 0.003);
            d[i] = (float) std::tanh (2.2 * s);
        }
        normalise (b, 0.60f);
        return b;
    }

    inline juce::AudioBuffer<float> kick()
    {
        auto b = make (0.55); auto* d = b.getWritePointer (0);
        juce::Random rng (1);
        double ph = 0.0;
        for (int i = 0; i < b.getNumSamples(); ++i)
        {
            const double t = i / kRate;
            const double f = 46.0 + 120.0 * std::exp (-t / 0.035);
            ph += juce::MathConstants<double>::twoPi * f / kRate;
            double s = std::sin (ph) * std::exp (-t / 0.30);
            s += (rng.nextFloat() * 2.0 - 1.0) * 0.35 * std::exp (-t / 0.0015);   // beater click
            d[i] = (float) std::tanh (1.6 * s);
        }
        normalise (b, 0.60f);
        return b;
    }

    inline juce::AudioBuffer<float> snare()
    {
        auto b = make (0.4); auto* d = b.getWritePointer (0);
        juce::Random rng (2);
        juce::IIRFilter hp, lp;
        hp.setCoefficients (juce::IIRCoefficients::makeHighPass (kRate, 900.0));
        lp.setCoefficients (juce::IIRCoefficients::makeLowPass (kRate, 9000.0));
        double p1 = 0, p2 = 0;
        for (int i = 0; i < b.getNumSamples(); ++i)
        {
            const double t = i / kRate;
            p1 += juce::MathConstants<double>::twoPi * (180.0 + 40.0 * std::exp (-t / 0.01)) / kRate;
            p2 += juce::MathConstants<double>::twoPi * 330.0 / kRate;
            const double tone  = (0.6 * std::sin (p1) + 0.3 * std::sin (p2)) * std::exp (-t / 0.05);
            const float  noise = lp.processSingleSampleRaw (hp.processSingleSampleRaw (rng.nextFloat() * 2.0f - 1.0f));
            d[i] = (float) (tone + 0.9 * noise * std::exp (-t / 0.11));
        }
        normalise (b, 0.50f);
        return b;
    }

    inline juce::AudioBuffer<float> clap()
    {
        auto b = make (0.45); auto* d = b.getWritePointer (0);
        juce::Random rng (3);
        juce::IIRFilter bp;
        bp.setCoefficients (juce::IIRCoefficients::makeBandPass (kRate, 1200.0, 1.2));
        for (int i = 0; i < b.getNumSamples(); ++i)
        {
            const double t = i / kRate;
            double env = 0.0;
            for (double o : { 0.0, 0.011, 0.022 })
                if (t >= o) env = juce::jmax (env, std::exp (-(t - o) / 0.005));
            if (t >= 0.031) env = juce::jmax (env, 0.8 * std::exp (-(t - 0.031) / 0.09));
            d[i] = (float) (bp.processSingleSampleRaw (rng.nextFloat() * 2.0f - 1.0f) * env);
        }
        normalise (b, 0.45f);
        return b;
    }

    inline juce::AudioBuffer<float> hat (double seconds, double decay, int seed)
    {
        auto b = make (seconds); auto* d = b.getWritePointer (0);
        juce::Random rng (seed);
        juce::IIRFilter hp1, hp2, bp;
        hp1.setCoefficients (juce::IIRCoefficients::makeHighPass (kRate, 7000.0));
        hp2.setCoefficients (juce::IIRCoefficients::makeHighPass (kRate, 7000.0));
        bp.setCoefficients (juce::IIRCoefficients::makeBandPass (kRate, 10000.0, 0.8));
        for (int i = 0; i < b.getNumSamples(); ++i)
        {
            const double t = i / kRate;
            const float raw = 0.7f * metal (t) + 0.5f * (rng.nextFloat() * 2.0f - 1.0f);
            const float s = hp2.processSingleSampleRaw (hp1.processSingleSampleRaw (bp.processSingleSampleRaw (raw)));
            d[i] = (float) (s * std::exp (-t / decay));
        }
        normalise (b, 0.30f);
        return b;
    }

    inline juce::AudioBuffer<float> tom (double baseHz, int seed)
    {
        auto b = make (0.7); auto* d = b.getWritePointer (0);
        juce::Random rng (seed);
        double ph = 0.0;
        for (int i = 0; i < b.getNumSamples(); ++i)
        {
            const double t = i / kRate;
            ph += juce::MathConstants<double>::twoPi * (baseHz + baseHz * 0.6 * std::exp (-t / 0.07)) / kRate;
            double s = std::sin (ph) * std::exp (-t / 0.28);
            s += (rng.nextFloat() * 2.0 - 1.0) * 0.15 * std::exp (-t / 0.01);
            d[i] = (float) std::tanh (1.3 * s);
        }
        normalise (b, 0.50f);
        return b;
    }

    inline juce::AudioBuffer<float> crash()
    {
        auto b = make (2.6); auto* d = b.getWritePointer (0);
        juce::Random rng (8);
        juce::IIRFilter hp, lp;
        hp.setCoefficients (juce::IIRCoefficients::makeHighPass (kRate, 3500.0));
        lp.setCoefficients (juce::IIRCoefficients::makeLowPass (kRate, 14000.0));
        for (int i = 0; i < b.getNumSamples(); ++i)
        {
            const double t = i / kRate;
            const float raw = 0.45f * metal (t * 1.37) + 0.8f * (rng.nextFloat() * 2.0f - 1.0f);
            const double env = (1.0 - std::exp (-t / 0.002)) * (0.6 * std::exp (-t / 0.12) + 0.4 * std::exp (-t / 0.9));
            d[i] = (float) (lp.processSingleSampleRaw (hp.processSingleSampleRaw (raw)) * env);
        }
        normalise (b, 0.30f);
        return b;
    }
}

inline juce::AudioBuffer<float> render (int sound)
{
    switch (sound)
    {
        case 0:  return detail::kickThump();
        case 8:  return detail::kick();
        case 1:  return detail::snare();
        case 2:  return detail::clap();
        case 3:  return detail::hat (0.15, 0.028, 4);
        case 4:  return detail::hat (0.9, 0.26, 5);
        case 5:  return detail::tom (92.0, 6);
        case 6:  return detail::tom (148.0, 7);
        default: return detail::crash();
    }
}
} // namespace pt::kit
