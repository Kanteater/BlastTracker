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
constexpr int kMaxPatterns  = 200;  // IT allows 200 patterns
constexpr int kMaxOrders    = 256;
constexpr int kDefaultSpeed = 6;    // ticks per row, like IT's default speed
constexpr int kDefaultNote  = 60;   // C-5 in IT numbering (0 = C-0); plays the sample at its own pitch
constexpr int kNoteCut      = 254;  // "^^^" in IT
constexpr int kNoteOff      = 255;  // "===" in IT
constexpr int kMaxRetrigChain = 32; // how far up a Q-without-note looks for its note

// IT effect letters are stored as numbers: A = 1, B = 2, ... Z = 26.
constexpr int fxLetter (char c) { return c - 'A' + 1; }
constexpr int kFxRetrig = fxLetter ('Q');   // Qxy: retrigger every y ticks, x = volume change
constexpr int kFxS      = fxLetter ('S');   // SDx: note delay of x ticks

struct Cell
{
    int16_t note       = -1;   // -1 = empty, 0..119 = C-0..B-9, 254 = cut, 255 = off
    uint8_t instrument = 0;    // 0 = none, 1.. = sample/instrument number
    int8_t  volume     = -1;   // -1 = empty volume column (plays at 64), else 0..64
    uint8_t effect     = 0;    // 0 = none, else IT letter number
    uint8_t param      = 0;

    bool hasHit() const noexcept      { return note >= 0 && note <= 119; }
    bool isCutOrOff() const noexcept  { return note == kNoteCut || note == kNoteOff; }
    bool isEmpty() const noexcept     { return note < 0 && instrument == 0 && volume < 0 && effect == 0; }
    int  vol() const noexcept         { return volume < 0 ? 64 : volume; }

    int delayTicks() const noexcept
    {
        return (effect == kFxS && (param >> 4) == 0xD) ? (param & 0x0F) : 0;
    }
    int retrigTicks() const noexcept   { return effect == kFxRetrig ? (param & 0x0F) : 0; }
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

struct Pattern
{
    int rows        = 64;
    int rowsPerBeat = 4;    // IT "minor highlight"
    int beatsPerBar = 4;    // rows per bar (IT "major highlight") = rowsPerBeat * beatsPerBar

    std::array<std::array<Cell, kMaxLanes>, kMaxRows> cells {};

    int rowsPerBar() const noexcept { return juce::jmax (1, rowsPerBeat * beatsPerBar); }
    double lengthInBeats() const noexcept { return (double) rows / rowsPerBeat; }

    Cell&       at (int row, int lane)       noexcept { return cells[(size_t) row][(size_t) lane]; }
    const Cell& at (int row, int lane) const noexcept { return cells[(size_t) row][(size_t) lane]; }

    void clearAll() noexcept { for (auto& r : cells) for (auto& c : r) c.clear(); }

    // A row that only carries Q (no note) continues retriggering the note above it.
    bool isRetrigContinuation (int row, int lane) const noexcept
    {
        const auto& c = at (row, lane);
        return c.note < 0 && c.retrigTicks() > 0;
    }

    // Musical time of a cell in beats, including its note delay.
    double cellBeat (int row, const Cell& c, int speed) const noexcept
    {
        return (row + (double) c.delayTicks() / speed) / rowsPerBeat;
    }

    // Insert / delete a row in one channel, like IT's Ins / Del keys.
    void insertRow (int row, int lane) noexcept
    {
        for (int r = rows - 1; r > row; --r) at (r, lane) = at (r - 1, lane);
        if (row < rows) at (row, lane).clear();
    }
    void deleteRow (int row, int lane) noexcept
    {
        for (int r = row; r < rows - 1; ++r) at (r, lane) = at (r + 1, lane);
        at (rows - 1, lane).clear();
    }

    //--------------------------------------------------------------------------
    // Change rows per beat while keeping every hit at its musical time. The
    // pattern length is scaled so it covers the same number of beats. Hits snap
    // to the nearest tick; anything between rows becomes an SDx note delay.
    // A retriggered note snaps to the nearest row (its effect column is busy),
    // keeps its retrigger rate in real time, and gets Q on following rows if its
    // retriggers no longer fit in one row.
    static Pattern requantized (const Pattern& src, int newRowsPerBeat, int speed)
    {
        Pattern dst;
        dst.rowsPerBeat = juce::jlimit (1, 64, newRowsPerBeat);
        dst.beatsPerBar = src.beatsPerBar;
        dst.rows = juce::jlimit (1, kMaxRows,
                                 (int) std::lround ((double) src.rows * dst.rowsPerBeat / src.rowsPerBeat));
        const double scale = (double) dst.rowsPerBeat / src.rowsPerBeat;

        for (int r = 0; r < src.rows; ++r)
            for (int l = 0; l < kMaxLanes; ++l)
            {
                const auto& c = src.at (r, l);
                if (! c.hasHit() && ! c.isCutOrOff()) continue;   // continuation rows are rebuilt below

                // How far does this note's retrigger run? (its own row plus any Q rows after it)
                int chainEnd = r;
                if (c.hasHit())
                    while (chainEnd + 1 < src.rows && src.isRetrigContinuation (chainEnd + 1, l)) ++chainEnd;
                const int srcEvery = c.retrigTicks() > 0 ? c.retrigTicks()
                                   : chainEnd > r ? src.at (r + 1, l).retrigTicks() : 0;
                const int srcMode  = c.retrigTicks() > 0 ? c.retrigVolMode()
                                   : chainEnd > r ? src.at (r + 1, l).retrigVolMode() : 0;

                const double beats = src.cellBeat (r, c, speed);
                Cell nc = c;
                int row = 0;

                if (srcEvery > 0)
                {
                    row = (int) std::lround (beats * dst.rowsPerBeat);
                    const int every = juce::jlimit (1, 15, (int) std::lround (srcEvery * scale));
                    nc.setRetrig (every, srcMode);
                    if (row < 0 || row >= dst.rows || dst.at (row, l).hasHit()) continue;
                    dst.at (row, l) = nc;

                    // Continue with Q on the rows the retriggers now spill into.
                    const double endBeat = (double) (chainEnd + 1) / src.rowsPerBeat;
                    const int lastRow = (int) std::ceil (endBeat * dst.rowsPerBeat - 1.0e-9) - 1;
                    for (int rr = row + 1; rr <= lastRow && rr < dst.rows; ++rr)
                    {
                        if (! dst.at (rr, l).isEmpty()) break;
                        dst.at (rr, l).setRetrig (every, srcMode);
                    }
                    continue;
                }

                const long ticks = std::lround (beats * dst.rowsPerBeat * speed);
                row = (int) (ticks / speed);
                if (c.effect != 0 && c.delayTicks() == 0) { nc.effect = c.effect; nc.param = c.param; }
                else { nc.effect = 0; nc.param = 0; nc.setDelay ((int) (ticks % speed)); }

                if (row < 0 || row >= dst.rows) continue;
                auto& target = dst.at (row, l);
                if (! target.hasHit() && ! target.isCutOrOff())
                    target = nc;   // first hit wins if two land together; a hit beats a Q-continuation
            }
        return dst;
    }
};

//------------------------------------------------------------------------------
// What happens on one tick of one channel.
struct TickEvent
{
    enum Kind { None, Note, Cut, Off } kind = None;
    int vol  = 64;
    int note = kDefaultNote;
};

inline TickEvent eventAt (const Pattern& p, int row, int lane, int tick, int speed) noexcept
{
    TickEvent ev;
    const Cell& c = p.at (row, lane);
    const int d = c.delayTicks();

    if (tick == d && d < speed)   // IT: a delay >= speed never plays
    {
        if (c.hasHit())            { ev.kind = TickEvent::Note; ev.vol = c.vol(); ev.note = c.note; return ev; }
        if (c.note == kNoteCut)    { ev.kind = TickEvent::Cut; return ev; }
        if (c.note == kNoteOff)    { ev.kind = TickEvent::Off; return ev; }
    }

    // Retrigger. A row without Q never retriggers. A Q row without a note
    // continues the note above, as long as every row in between also has Q.
    if (c.retrigTicks() <= 0) return ev;
    int origin = row;
    if (! c.hasHit())
    {
        if (c.isCutOrOff()) return ev;
        origin = -1;
        for (int r = row - 1; r >= juce::jmax (0, row - kMaxRetrigChain); --r)
        {
            const auto& pc = p.at (r, lane);
            if (pc.hasHit()) { origin = r; break; }
            if (pc.retrigTicks() <= 0 || pc.isCutOrOff()) return ev;
        }
        if (origin < 0) return ev;
    }

    const auto& oc = p.at (origin, lane);
    if (oc.delayTicks() >= speed) return ev;
    const int start  = origin * speed + oc.delayTicks();
    const int target = row * speed + tick;
    if (target <= start) return ev;

    int v = oc.vol(), counter = 0;
    for (int t = start + 1; t <= target; ++t)
    {
        const auto& rc = p.at (t / speed, lane);
        const int every = rc.retrigTicks();
        ++counter;
        if (every > 0 && counter >= every)
        {
            counter = 0;
            v = applyRetrigVolume (v, rc.retrigVolMode());
            if (t == target) { ev.kind = TickEvent::Note; ev.vol = v; ev.note = oc.note; return ev; }
        }
    }
    return ev;
}

//------------------------------------------------------------------------------
// A song: the patterns plus an IT-style order list.
struct Song
{
    std::vector<Pattern> patterns;
    std::vector<int>     order { 0 };
    int speed = kDefaultSpeed;

    Song() { patterns.reserve (kMaxPatterns); patterns.emplace_back(); }

    int clampPattern (int i) const noexcept { return juce::jlimit (0, (int) patterns.size() - 1, i); }

    double lengthInBeats() const noexcept
    {
        double total = 0.0;
        for (int o : order) total += patterns[(size_t) clampPattern (o)].lengthInBeats();
        return total;
    }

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
                    if (c.isEmpty()) continue;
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
            if (! pt.hasType ("Pattern") || (int) s.patterns.size() >= kMaxPatterns) continue;
            Pattern p;
            p.rows        = juce::jlimit (1, kMaxRows, (int) pt.getProperty ("rows", 64));
            p.rowsPerBeat = juce::jlimit (1, 64, (int) pt.getProperty ("rowsPerBeat", 4));
            p.beatsPerBar = juce::jlimit (1, 32, (int) pt.getProperty ("beatsPerBar", 4));
            for (auto h : pt)
            {
                const int r = h.getProperty ("r", -1), l = h.getProperty ("c", -1);
                if (r < 0 || r >= p.rows || l < 0 || l >= kMaxLanes) continue;
                auto& c = p.at (r, l);
                const int n = h.getProperty ("n", -1);
                c.note       = (int16_t) ((n >= 0 && n <= 119) || n == kNoteCut || n == kNoteOff ? n : -1);
                c.instrument = (uint8_t) juce::jlimit (0, 99, (int) h.getProperty ("i", 0));
                c.volume     = (int8_t)  juce::jlimit (-1, 64, (int) h.getProperty ("v", -1));
                c.effect     = (uint8_t) juce::jlimit (0, 26, (int) h.getProperty ("fx", 0));
                c.param      = (uint8_t) juce::jlimit (0, 255, (int) h.getProperty ("fp", 0));
            }
            s.patterns.push_back (p);
        }
        if (s.patterns.empty()) s.patterns.emplace_back();

        s.order.clear();
        for (auto& tok : juce::StringArray::fromTokens (song.getProperty ("order").toString(), ",", ""))
            if (tok.isNotEmpty() && (int) s.order.size() < kMaxOrders)
                s.order.push_back (s.clampPattern (tok.getIntValue()));
        if (s.order.empty()) s.order.push_back (0);
        return s;
    }
};
} // namespace pt
