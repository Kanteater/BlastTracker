#pragma once

// Colours shared by the step view now and the tracker view in Phase 2.
// Row shading follows Schism/Impulse Tracker's major/minor row highlight.

#include <JuceHeader.h>

namespace pt::colours
{
inline const juce::Colour barRow   { 0xff5a3f36 };  // first row of a bar (IT major highlight)
inline const juce::Colour beatRow  { 0xff34302c };  // first row of a beat (IT minor highlight)
inline const juce::Colour otherRow { 0xff000000 };
inline const juce::Colour gridLine { 0xff1e1b19 };
inline const juce::Colour outside  { 0xff121110 };  // past the end of the pattern

inline const juce::Colour background { 0xff181614 };
inline const juce::Colour panel      { 0xff24201d };
inline const juce::Colour text       { 0xffd8d0c4 };
inline const juce::Colour dimText    { 0xff8a8078 };
inline const juce::Colour accent     { 0xffd8a04a };

inline juce::Colour rowShade (int row, int rowsPerBeat, int rowsPerBar)
{
    if (rowsPerBar > 0 && row % rowsPerBar == 0)  return barRow;
    if (rowsPerBeat > 0 && row % rowsPerBeat == 0) return beatRow;
    return otherRow;
}

// Default per-lane colours (also the Phase 2 tracker channel colours).
inline juce::Colour defaultLane (int lane)
{
    static const juce::uint32 c[] = {
        0xffe05a3a,  // kick
        0xffe8c547,  // snare
        0xfff08bc0,  // clap
        0xff5ec7d6,  // closed hat
        0xff4a90e2,  // open hat
        0xff8fd16a,  // low tom
        0xffc3e86b,  // high tom
        0xffb48ae8,  // crash
        0xffe0914a, 0xff6ad1b0, 0xffd66a6a, 0xff9aa4ff,
        0xffe8e08a, 0xff7fb5d9, 0xffc98fd0, 0xffa0c080 };
    return juce::Colour (c[lane % 16]);
}
} // namespace pt::colours
