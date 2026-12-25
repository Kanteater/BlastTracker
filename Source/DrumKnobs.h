#pragma once

// The knobs of a drum lane: names, ranges and what they mean to the engine.
// Everything the test pages could turn is in here. One list drives the plugin's
// parameters, the panel and the drum files' start settings.

#include <JuceHeader.h>
#include "DrumEngine.h"

namespace pt::knobs
{
enum Id { Tune, Size, Ring, Bend, Beater, Noise, Dynamics, Variation, Clip, Crunch,          // the ten main ones
          Tone, Click, Wires, Decay, Gate, Release, Rattle, Choke, Crack, Slide, Square, Strikes, Spread, Range,
          Follow, Sampler, Overlap, Flat, Count };
constexpr int kMain = 10, kFirstSwitch = Follow;

struct Def
{
    const char* id; const char* name;
    float lo, hi, step, normal, mid;    // mid: the value at the middle of the travel, 0 = halfway
    const char* unit;
    const char* tip;
    bool snareOnly = false;
};

inline const std::array<Def, Count>& all()
{
    static const std::array<Def, Count> d { {
        { "tune",      "Tune",       -24, 24, .01f, 0, 0,     " st", "Pitch of the drum. The noise stays where it is" },
        { "size",      "Size",       -12, 12, .01f, 0, 0,     " st", "Makes the whole drum smaller or bigger, noise included" },
        { "ring",      "Ring",       25, 400, 1, 100, 100,    " %",  "How long it rings after the hit. The attack stays the same" },
        { "bend",      "Pitch drop", 0, 500, 1, 100, 100,     " %",  "How far the pitch falls after the hit, from none to an 808 dive" },
        { "beater",    "Beater",     -100, 100, 1, 0, 0,      "",    "Left: soft felt. Right: hard plastic" },
        { "noise",     "Noise",      -30, 12, .1f, 0, 0,      " dB", "Level of the hiss, slap and rattle" },
        { "dynamics",  "Dynamics",   0, 200, 1, 100, 0,       " %",  "How much the tone changes between soft and hard hits. At zero, soft hits are only quieter" },
        { "variation", "Variation",  0, 200, 1, 100, 0,       " %",  "How different one hit is from the next. At zero, only the hiss still changes a little" },
        { "clip",      "Clipping",   0, 30, .1f, 0, 0,        " dB", "A fixed ceiling. Loud hits break up first, soft ones stay clean" },
        { "crunch",    "Crunch",     0, 100, 1, 0, 0,         " %",  "Old-sampler grit, the same on every hit. 50 % is the sample's own sampler, or a typical old one" },

        { "tone",      "Tone",       -30, 12, .1f, 0, 0,      " dB", "Level of the drum's ringing, against the noise" },
        { "click",     "Click",      -30, 12, .1f, 0, 0,      " dB", "Level of the stick's sharp first moment", true },
        { "wires",     "Wires",      -30, 12, .1f, 0, 0,      " dB", "Level of the snare wires. All the way left they are off, and the drum rings longer", true },
        { "decay",     "Decay",      20, 200, 1, 100, 100,    " %",  "How long the wires take to fade", true },
        { "gate",      "Gate",       40, 1000, 1, 1000, 250,  " ms", "The wires hold until this moment, then drop. All the way right, it is off", true },
        { "release",   "Release",    20, 800, 1, 100, 200,    " ms", "How long the drop takes once the gate closes", true },
        { "rattle",    "Rattle",     0, 250, 1, 100, 0,       " %",  "How deep the wires pulse as they bounce", true },
        { "choke",     "Overtones",  0, 200, 1, 40, 0,        " %",  "How much faster than the rest of the drum the ringing goes away on soft hits", true },
        { "crack",     "Crack",      0, 100, 1, 50, 0,        " %",  "How much the hardest hits get more stick crack instead of more hiss", true },
        { "slide",     "Slide",      0, 25, .1f, 0, 0,        " %",  "How far the ringing slides down in pitch as it fades, more on harder hits" },
        { "square",    "Square",     0, 6, 1, 0, 0,           "",    "Turns this many of the strongest tones into square waves" },
        { "strikes",   "Strikes",    1, 4, 1, 1, 0,           "",    "Several quick strikes in a row: flams, drags, claps" },
        { "spread",    "Spread",     5, 80, .5f, 15, 25,      " ms", "Time between those strikes" },
        { "range",     "Vol range",     0, 48, .1f, 21, 0,       " dB", "How much louder the hardest hit is than the softest. The tone doesn't change with it" },

        { "follow",    "Pitch drop follows strength", 0, 1, 1, 1, 0, "", "On: soft hits drop less, like a real drum. Off: always the same drop, like a drum machine" },
        { "sampler",   "Lower notes are longer",      0, 1, 1, 1, 0, "", "On: notes change pitch and length together, like a sampler or tracker. Off: only the pitch" },
        { "overlap",   "Hits ring over each other",   0, 1, 1, 0, 0, "", "On: a new hit doesn't stop the last one. Off: it does, as on a tracker channel" },
        { "flat",      "Steps only change volume",    0, 1, 1, 0, 0, "", "On: every hit is struck equally hard. Off: a step's volume is how hard the drum is hit" } } };
    return d;
}

// An open hat has no pitch drop, and its hundreds of notes don't slide or turn into square waves.
inline bool notForHats (int k) { return k == Bend || k == Slide || k == Square || k == Follow; }

inline bool isSwitch (int k) { return k >= kFirstSwitch; }

inline juce::String text (int k, float v)
{
    const auto& d = all()[(size_t) k];
    if (isSwitch (k)) return v > .5f ? "on" : "off";
    if ((k == Clip || k == Crunch) && v <= 0) return "off";
    if (k == Gate && v >= d.hi) return "off";
    if ((k == Noise || k == Tone || k == Click || k == Wires) && v <= d.lo) return "off";
    const int places = d.step >= 1 ? 0 : 1;
    if (std::abs (v) < (places == 0 ? .5f : .05f)) return juce::String ("0") + d.unit;
    const bool sign = (k == Tune || k == Size || k == Beater || k == Noise || k == Tone || k == Click || k == Wires) && v > 0;
    return (sign ? "+" : "") + (places == 0 ? juce::String (juce::roundToInt (v)) : juce::String (v, places)) + d.unit;
}

inline float value (int k, const juce::String& s)
{
    const auto& d = all()[(size_t) k];
    if (s.containsIgnoreCase ("off")) return k == Gate ? d.hi : d.lo;
    if (s.containsIgnoreCase ("on")) return d.hi;
    return juce::jlimit (d.lo, d.hi, s.retainCharacters ("-0123456789.").getFloatValue());
}

struct Settings { drum::Knobs k; int strikes = 1; double spread = .015; bool overlap = false, flat = false; };

template <typename F> Settings toEngine (F&& at)
{
    Settings s; auto& k = s.k;
    k.tune = at (Tune); k.size = at (Size); k.ring = at (Ring) / 100; k.bend = at (Bend) / 100; k.beater = at (Beater) / 100;
    k.noise = at (Noise); k.dynamics = at (Dynamics) / 100; k.variation = at (Variation) / 100; k.clip = at (Clip); k.crunch = at (Crunch);
    k.tone = at (Tone); k.click = at (Click); k.wires = at (Wires); k.decay = at (Decay) / 100;
    k.gate = at (Gate) >= all()[Gate].hi ? -1.0 : at (Gate) / 1000; k.release = at (Release) / 1000; k.rattle = at (Rattle) / 100;
    k.choke = at (Choke) / 100; k.crack = at (Crack) / 100; k.slide = at (Slide) / 100; k.square = juce::roundToInt (at (Square)); k.range = at (Range);
    k.follow = at (Follow) > .5f; k.sampler = at (Sampler) > .5f;
    s.strikes = juce::roundToInt (at (Strikes)); s.spread = at (Spread) / 1000; s.overlap = at (Overlap) > .5f; s.flat = at (Flat) > .5f;
    return s;
}
} // namespace pt::knobs
