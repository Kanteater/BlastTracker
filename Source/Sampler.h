#pragma once

// Sample playback: one sample per lane, a shared pool of voices, choke groups.
// Everything here runs on the audio thread except loading (done elsewhere).

#include <JuceHeader.h>
#include <array>
#include <memory>
#include "Pattern.h"
#include "DrumFile.h"

namespace pt
{
struct SampleData
{
    juce::AudioBuffer<float> buffer;   // 1 or 2 channels
    double sampleRate = 48000.0;
    juce::String name;
    juce::File file;                   // empty = built-in sound
    int builtIn = -1;                  // which built-in sound, or -1
    int number = 0;                    // which sample of a tracker file (from 1), or 0
};

struct Lane
{
    juce::String name;
    juce::Colour colour;
    int midiNote   = 36;
    int chokeGroup = 0;                // 0 = none
    std::unique_ptr<SampleData> sample;
    std::unique_ptr<DrumData> drum;    // if there is one, the lane plays it instead of the sample
    bool playSample = false;           // unless this is on, to compare the two
    juce::uint32 sampleTicket = 0;     // changes with every new sample

    const DrumData* playingDrum() const { return playSample ? nullptr : drum.get(); }
};

struct Trigger
{
    enum Kind : uint8_t { Note, Cut, Off };
    int   offset;    // sample position inside the block
    int   lane;
    float gain;      // already includes velocity sensitivity
    float rate;      // playback speed from the note (C-5 = 1)
    Kind  kind;
    float strength = 100;   // drums only: how hard the hit is (%), its pitch, and where it is in the song
    float note = 0;
    uint64_t seed = 0;
};

class Sampler
{
public:
    static constexpr int kVoices = 64;

    void prepare (double sr) { hostRate = sr; allOff(); }
    void allOff() { for (auto& v : voices) v.active = false; }

    void stopLane (int lane) { for (auto& v : voices) if (v.lane == lane) v.active = false; }

    // Note cut / note off: fade out whatever this lane is playing.
    void releaseLane (int lane, double seconds)
    {
        const float step = 1.0f / (float) juce::jmax (1.0, seconds * hostRate);
        for (auto& v : voices)
            if (v.active && v.lane == lane) v.fadeStep = juce::jmax (v.fadeStep, step);
    }

    void trigger (const std::array<Lane, kMaxLanes>& lanes, int lane, float gain, float rate = 1.0f)
    {
        const auto* s = lanes[(size_t) lane].sample.get();
        if (s == nullptr || s->buffer.getNumSamples() == 0) return;

        if (const int g = lanes[(size_t) lane].chokeGroup; g > 0)
            for (auto& v : voices)
                if (v.active && v.lane != lane && lanes[(size_t) v.lane].chokeGroup == g)
                    v.fadeStep = 1.0f / (float) (0.006 * hostRate);

        Voice* free = nullptr;
        for (auto& v : voices) if (! v.active) { free = &v; break; }
        if (free == nullptr)   // steal the voice that has played longest
        {
            free = &voices[0];
            for (auto& v : voices) if (v.age > free->age) free = &v;
        }
        *free = Voice();
        free->active = true;
        free->lane   = lane;
        free->sample = s;
        free->inc    = s->sampleRate / hostRate * rate;
        free->gain   = gain;
    }

    // laneL/laneR: per-lane output gains for this block (volume and pan).
    void render (juce::AudioBuffer<float>& out, int start, int num,
                 const float* laneL, const float* laneR)
    {
        if (num <= 0) return;
        float* L = out.getWritePointer (0, start);
        float* R = out.getNumChannels() > 1 ? out.getWritePointer (1, start) : nullptr;

        for (auto& v : voices)
        {
            if (! v.active) continue;
            const auto& buf = v.sample->buffer;
            const int len = buf.getNumSamples();
            const float* s0 = buf.getReadPointer (0);
            const float* s1 = buf.getNumChannels() > 1 ? buf.getReadPointer (1) : s0;
            const float gl = v.gain * laneL[v.lane], gr = v.gain * laneR[v.lane];

            for (int i = 0; i < num; ++i)
            {
                const int idx = (int) v.pos;
                if (idx + 1 >= len || v.fade <= 0.0f) { v.active = false; break; }
                const float frac = (float) (v.pos - idx);
                const float a = s0[idx] + frac * (s0[idx + 1] - s0[idx]);
                const float b = s1[idx] + frac * (s1[idx + 1] - s1[idx]);
                L[i] += a * gl * v.fade;
                if (R != nullptr) R[i] += b * gr * v.fade;
                v.pos += v.inc;
                if (v.fadeStep > 0.0f) v.fade -= v.fadeStep;
            }
            v.age += num;
        }
    }

private:
    struct Voice
    {
        bool active = false;
        int lane = 0;
        const SampleData* sample = nullptr;
        double pos = 0.0, inc = 1.0;
        float gain = 1.0f;
        float fade = 1.0f, fadeStep = 0.0f;
        juce::int64 age = 0;
    };

    std::array<Voice, kVoices> voices;
    double hostRate = 44100.0;
};
} // namespace pt
