#pragma once

// The pattern model. It is shaped like an Impulse Tracker (.it) pattern so it
// can map 1:1 to .it later: rows, channels (one per drum lane), and cells that
// hold note / instrument / volume column / effect + parameter.

#include <JuceHeader.h>
#include <array>
#include <vector>
#include <cmath>

namespace pt
{
constexpr int kMaxLanes     = 16;   // model limit (IT itself allows 64 channels)
constexpr int kDefaultLanes = 8;
constexpr int kMaxRows      = 200;  // IT allows 1..200 rows per pattern
constexpr int kDefaultSpeed = 6;    // ticks per row, like IT's default speed
constexpr int kDefaultNote  = 60;   // C-5 in IT numbering (0 = C-0)

// IT effect letters are stored as numbers: A = 1, B = 2, ... Z = 26.
constexpr int fxLetter (char c) { return c - 'A' + 1; }
constexpr int kFxRetrig = fxLetter ('Q');   // Qxy: retrigger every y ticks, x = volume change
constexpr int kFxS      = fxLetter ('S');   // SDx: note delay of x ticks

struct Cell
{
    int16_t note       = -1;   // -1 = empty, 0..119 = C-0..B-9
    uint8_t instrument = 0;    // 0 = none, 1.. = sample/instrument number
    int8_t  volume     = -1;   // -1 = empty volume column (plays at 64), else 0..64
    uint8_t effect     = 0;    // 0 = none, else IT letter number
    uint8_t param      = 0;

    bool hasHit() const noexcept      { return note >= 0; }
    int  vol() const noexcept         { return volume < 0 ? 64 : volume; }

    int delayTicks() const noexcept
    {
        return (effect == kFxS && (param >> 4) == 0xD) ? (param & 0x0F) : 0;
    }
    int retrigTicks() const noexcept  { return effect == kFxRetrig ? (param & 0x0F) : 0; }
    int retrigVolMode() const noexcept { return effect == kFxRetrig ? (param >> 4) : 0; }

    void setDelay (int ticks) noexcept
    {
        if (ticks <= 0) { if (effect == kFxS && (param >> 4) == 0xD) { effect = 0; param = 0; } return; }
        effect = (uint8_t) kFxS;
        param  = (uint8_t) (0xD0 | juce::jlimit (1, 15, ticks));
    }
    void setRetrig (int everyTicks, int volMode = 0) noexcept
    {
        if (everyTicks <= 0) { if (effect == kFxRetrig) { effect = 0; param = 0; } return; }
        effect = (uint8_t) kFxRetrig;
        param  = (uint8_t) ((juce::jlimit (0, 15, volMode) << 4) | juce::jlimit (1, 15, everyTicks));
    }
    void clear() noexcept { *this = Cell(); }
};

// IT's retrigger volume-change table (the x in Qxy). Volume range 0..64.
inline int applyRetrigVolume (int v, int mode) noexcept
{
    switch (mode)
    {
        case 0x1: v -= 1;  break;   case 0x2: v -= 2;  break;
        case 0x3: v -= 4;  break;   case 0x4: v -= 8;  break;
        case 0x5: v -= 16; break;   case 0x6: v = v * 2 / 3; break;
        case 0x7: v = v / 2; break;
        case 0x9: v += 1;  break;   case 0xA: v += 2;  break;
        case 0xB: v += 4;  break;   case 0xC: v += 8;  break;
        case 0xD: v += 16; break;   case 0xE: v = v * 3 / 2; break;
        case 0xF: v = v * 2; break;
        default: break;             // 0 and 8: no change
    }
    return juce::jlimit (0, 64, v);
}

// Does this cell sound on tick `tick` (0..speed-1) of its row? If so, at what volume (0..64)?
inline bool triggerAt (const Cell& c, int tick, int speed, int& volOut) noexcept
{
    if (! c.hasHit()) return false;
    const int start = c.delayTicks();
    if (start >= speed || tick < start) return false;   // IT: a delay >= speed never plays

    int v = c.vol();
    if (tick == start) { volOut = v; return true; }

    const int every = c.retrigTicks();
    if (every <= 0) return false;
    const int since = tick - start;
    if (since % every != 0) return false;

    const int mode = c.retrigVolMode();
    for (int i = 0; i < since / every; ++i)
        v = applyRetrigVolume (v, mode);
    volOut = v;
    return true;
}

struct Pattern
{
    int rows        = 64;
    int rowsPerBeat = 4;    // IT "minor highlight"
    int beatsPerBar = 4;    // rows per bar (IT "major highlight") = rowsPerBeat * beatsPerBar

    std::array<std::array<Cell, kMaxLanes>, kMaxRows> cells {};

    int rowsPerBar() const noexcept { return juce::jmax (1, rowsPerBeat * beatsPerBar); }

    Cell&       at (int row, int lane)       noexcept { return cells[(size_t) row][(size_t) lane]; }
    const Cell& at (int row, int lane) const noexcept { return cells[(size_t) row][(size_t) lane]; }

    void clearAll() noexcept { for (auto& r : cells) for (auto& c : r) c.clear(); }

    // Musical time of a hit in beats, including its note delay.
    double hitBeat (int row, const Cell& c, int speed) const noexcept
    {
        return (row + (double) c.delayTicks() / speed) / rowsPerBeat;
    }

    //--------------------------------------------------------------------------
    // Change rows per beat while keeping every hit at its musical time. The
    // pattern length is scaled so it covers the same number of beats. Hits snap
    // to the nearest tick; anything between rows becomes an SDx note delay.
    // A cell that already uses its effect column for a retrigger snaps to the
    // nearest row instead (the effect column only holds one effect).
    static Pattern requantized (const Pattern& src, int newRowsPerBeat, int speed)
    {
        Pattern dst;
        dst.rowsPerBeat = juce::jlimit (1, 64, newRowsPerBeat);
        dst.beatsPerBar = src.beatsPerBar;
        dst.rows = juce::jlimit (1, kMaxRows,
                                 (int) std::lround ((double) src.rows * dst.rowsPerBeat / src.rowsPerBeat));

        for (int r = 0; r < src.rows; ++r)
            for (int l = 0; l < kMaxLanes; ++l)
            {
                const auto& c = src.at (r, l);
                if (! c.hasHit()) continue;

                const double beats = src.hitBeat (r, c, speed);
                Cell nc = c;
                int row = 0;

                if (c.retrigTicks() > 0)
                {
                    row = (int) std::lround (beats * dst.rowsPerBeat);
                    // keep the retrigger rate the same in real time
                    const int every = (int) std::lround ((double) c.retrigTicks() * dst.rowsPerBeat / src.rowsPerBeat);
                    nc.setRetrig (juce::jlimit (1, 15, every), c.retrigVolMode());
                }
                else
                {
                    const long ticks = std::lround (beats * dst.rowsPerBeat * speed);
                    row = (int) (ticks / speed);
                    nc.effect = 0; nc.param = 0;
                    if (c.effect != 0 && c.delayTicks() == 0) { nc.effect = c.effect; nc.param = c.param; }
                    nc.setDelay ((int) (ticks % speed));
                }

                if (row < 0 || row >= dst.rows) continue;
                auto& target = dst.at (row, l);
                if (! target.hasHit()) target = nc;   // first hit wins if two land together
            }
        return dst;
    }
};

//------------------------------------------------------------------------------
// A song: the patterns plus an IT-style order list. Phase 1 plays order[0] only.
struct Song
{
    std::vector<Pattern> patterns { Pattern() };
    std::vector<int>     order    { 0 };
    int speed = kDefaultSpeed;

    Pattern&       current()       { return patterns[(size_t) juce::jlimit (0, (int) patterns.size() - 1, order.empty() ? 0 : order[0])]; }
    const Pattern& current() const { return patterns[(size_t) juce::jlimit (0, (int) patterns.size() - 1, order.empty() ? 0 : order[0])]; }

    juce::ValueTree toValueTree() const
    {
        juce::ValueTree song ("Song");
        song.setProperty ("speed", speed, nullptr);

        juce::StringArray ord;
        for (int o : order) ord.add (juce::String (o));
        song.setProperty ("order", ord.joinIntoString (","), nullptr);

        for (const auto& p : patterns)
        {
            juce::ValueTree pt ("Pattern");
            pt.setProperty ("rows", p.rows, nullptr);
            pt.setProperty ("rowsPerBeat", p.rowsPerBeat, nullptr);
            pt.setProperty ("beatsPerBar", p.beatsPerBar, nullptr);
            for (int r = 0; r < p.rows; ++r)
                for (int l = 0; l < kMaxLanes; ++l)
                {
                    const auto& c = p.at (r, l);
                    if (! c.hasHit() && c.effect == 0 && c.volume < 0) continue;
                    juce::ValueTree h ("Cell");
                    h.setProperty ("r", r, nullptr);
                    h.setProperty ("c", l, nullptr);
                    h.setProperty ("n", (int) c.note, nullptr);
                    h.setProperty ("i", (int) c.instrument, nullptr);
                    h.setProperty ("v", (int) c.volume, nullptr);
                    h.setProperty ("fx", (int) c.effect, nullptr);
                    h.setProperty ("fp", (int) c.param, nullptr);
                    pt.appendChild (h, nullptr);
                }
            song.appendChild (pt, nullptr);
        }
        return song;
    }

    static Song fromValueTree (const juce::ValueTree& song)
    {
        Song s;
        if (! song.hasType ("Song")) return s;
        s.speed = juce::jlimit (1, 31, (int) song.getProperty ("speed", kDefaultSpeed));
        s.patterns.clear();

        for (auto pt : song)
        {
            if (! pt.hasType ("Pattern")) continue;
            Pattern p;
            p.rows        = juce::jlimit (1, kMaxRows, (int) pt.getProperty ("rows", 64));
            p.rowsPerBeat = juce::jlimit (1, 64, (int) pt.getProperty ("rowsPerBeat", 4));
            p.beatsPerBar = juce::jlimit (1, 32, (int) pt.getProperty ("beatsPerBar", 4));
            for (auto h : pt)
            {
                const int r = h.getProperty ("r", -1), l = h.getProperty ("c", -1);
                if (r < 0 || r >= p.rows || l < 0 || l >= kMaxLanes) continue;
                auto& c = p.at (r, l);
                c.note       = (int16_t) juce::jlimit (-1, 119, (int) h.getProperty ("n", -1));
                c.instrument = (uint8_t) juce::jlimit (0, 255, (int) h.getProperty ("i", 0));
                c.volume     = (int8_t)  juce::jlimit (-1, 64, (int) h.getProperty ("v", -1));
                c.effect     = (uint8_t) juce::jlimit (0, 26, (int) h.getProperty ("fx", 0));
                c.param      = (uint8_t) juce::jlimit (0, 255, (int) h.getProperty ("fp", 0));
            }
            s.patterns.push_back (p);
        }
        if (s.patterns.empty()) s.patterns.emplace_back();

        s.order.clear();
        for (auto& tok : juce::StringArray::fromTokens (song.getProperty ("order").toString(), ",", ""))
            if (tok.isNotEmpty())
                s.order.push_back (juce::jlimit (0, (int) s.patterns.size() - 1, tok.getIntValue()));
        if (s.order.empty()) s.order.push_back (0);
        return s;
    }
};
} // namespace pt
