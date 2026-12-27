#pragma once

// The pattern model. It is shaped like an Impulse Tracker (.it) pattern so it
// can map 1:1 to .it later: rows, channels (one per drum lane), and cells that
// hold note / instrument / volume column / effect + parameter.
//
// Notes can also sit anywhere between the rows. A cell keeps how far its note is
// from the row ("nudge"), and a second or third note that falls into the same cell
// is kept in the pattern's list of extra notes. All views show and edit this one
// pattern; notes without a nudge play on exactly the same ticks as in IT.

#include <JuceHeader.h>
#include <array>
#include <vector>
#include <cmath>
#include <algorithm>

namespace pt
{
constexpr int kMaxLanes     = 16;   // model limit (IT itself allows 64 channels)
constexpr int kDefaultLanes = 8;
constexpr int kLaneOutputs  = 8;    // stereo outputs besides Main, for separate tracks in the DAW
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
    float   nudge      = 0;    // how far the note is from its row, in rows: -0.06 = 6 % early

    bool operator== (const Cell& o) const noexcept
    {
        return note == o.note && instrument == o.instrument && volume == o.volume && effect == o.effect && param == o.param && nudge == o.nudge;
    }
    bool hasNote() const noexcept     { return note >= 0; }                                  // a hit, a cut or an off
    int  percent() const noexcept     { return (int) std::lround (nudge * 100.0f); }         // as the views show it
    double offset (int speed) const noexcept { return (double) nudge + (double) delayTicks() / speed; }   // from the row, with its note delay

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

// A note that shares its cell with another one.
struct Extra
{
    int  row = 0, lane = 0;
    Cell cell;                 // its place is row + cell.nudge; it has no effects
    bool operator== (const Extra& o) const noexcept { return row == o.row && lane == o.lane && cell == o.cell; }
};

// One note, cut or off of a pattern with its exact place, for views that show time as it is.
struct Event
{
    double time = 0;           // in rows from the top of the pattern
    int    lane = 0;
    Cell   cell;
    int    row = 0;            // where it is kept: the cell itself...
    int    extra = -1;         // ...or this number in the list of extra notes
};

struct Pattern
{
    int rows        = 64;
    int rowsPerBeat = 4;    // IT "minor highlight"
    int beatsPerBar = 4;    // rows per bar (IT "major highlight") = rowsPerBeat * beatsPerBar

    std::array<std::array<Cell, kMaxLanes>, kMaxRows> cells {};
    std::vector<Extra> extras;   // in order: row, lane, nudge

    bool operator== (const Pattern& o) const noexcept
    {
        return rows == o.rows && rowsPerBeat == o.rowsPerBeat && beatsPerBar == o.beatsPerBar && cells == o.cells && extras == o.extras;
    }

    int rowsPerBar() const noexcept { return juce::jmax (1, rowsPerBeat * beatsPerBar); }
    double lengthInBeats() const noexcept { return (double) rows / rowsPerBeat; }

    Cell&       at (int row, int lane)       noexcept { return cells[(size_t) row][(size_t) lane]; }
    const Cell& at (int row, int lane) const noexcept { return cells[(size_t) row][(size_t) lane]; }

    void clearAll() noexcept { for (auto& r : cells) for (auto& c : r) c.clear(); extras.clear(); }

    // A row that only carries Q (no note) continues retriggering the note above it.
    bool isRetrigContinuation (int row, int lane) const noexcept
    {
        const auto& c = at (row, lane);
        return c.note < 0 && c.retrigTicks() > 0;
    }

    //--------------------------------------------------------------------------
    // Notes that share a cell

    static bool before (const Extra& a, const Extra& b) noexcept
    {
        return a.row != b.row ? a.row < b.row : a.lane != b.lane ? a.lane < b.lane : a.cell.nudge < b.cell.nudge;
    }
    // The extra notes of one cell: the first one's number, and how many there are.
    std::pair<int, int> extrasAt (int row, int lane) const noexcept
    {
        const auto less = [] (const Extra& e, std::pair<int, int> k) { return e.row != k.first ? e.row < k.first : e.lane < k.second; };
        const auto i = std::lower_bound (extras.begin(), extras.end(), std::make_pair (row, lane), less);
        int n = 0;
        while (i + n != extras.end() && (i + n)->row == row && (i + n)->lane == lane) ++n;
        return { (int) (i - extras.begin()), n };
    }
    int notesAt (int row, int lane) const noexcept { return (at (row, lane).hasNote() ? 1 : 0) + extrasAt (row, lane).second; }

    // Is anything off the rows (other than by a tick delay)? The tracker then shows its extra column.
    bool offGrid() const noexcept
    {
        if (! extras.empty()) return true;
        for (int r = 0; r < rows; ++r) for (const auto& c : cells[(size_t) r]) if (c.nudge != 0.0f) return true;
        return false;
    }

    //--------------------------------------------------------------------------
    // Notes at exact times (in rows). The pattern works out which cell they belong to.

    // Every note, cut and off, in order of time. lane -1 = all lanes.
    std::vector<Event> events (int speed, int lane = -1) const
    {
        std::vector<Event> v;
        for (int r = 0; r < rows; ++r)
            for (int l = juce::jmax (0, lane); l < (lane < 0 ? kMaxLanes : lane + 1); ++l)
                if (const auto& c = at (r, l); c.hasNote()) v.push_back ({ r + c.offset (speed), l, c, r, -1 });
        for (int i = 0; i < (int) extras.size(); ++i)
            if (const auto& e = extras[(size_t) i]; e.row < rows && (lane < 0 || e.lane == lane))
                v.push_back ({ e.row + (double) e.cell.nudge, e.lane, e.cell, e.row, i });
        std::stable_sort (v.begin(), v.end(), [] (const Event& a, const Event& b) { return a.time != b.time ? a.time < b.time : a.lane < b.lane; });
        return v;
    }

    double lastTime() const noexcept { return rows - 1.0e-3; }

    // Puts a note (or a cut or off) at an exact time and returns the time it got. A note
    // of the same lane at the very same time is replaced. The cell shows the note nearest
    // to its row, the others go to the list of extra notes. speed is only needed to read
    // the tick delays that are already there.
    double put (int lane, double time, Cell c, int speed)
    {
        time = juce::jlimit (0.0, lastTime(), time);
        const int row = juce::jlimit (0, rows - 1, (int) std::ceil (time - 0.5 - 1.0e-6));
        if (c.delayTicks() > 0) { c.effect = 0; c.param = 0; }          // the time says it all
        c.nudge = (float) (time - row);
        if (std::abs (c.nudge) < kOnRow) c.nudge = 0;

        auto& m = at (row, lane);
        const auto [first, count] = extrasAt (row, lane);
        for (int i = first; i < first + count; ++i)
            if (std::abs (extras[(size_t) i].cell.nudge - c.nudge) < kOnRow && sameKind (extras[(size_t) i].cell, c))
            {
                extras.erase (extras.begin() + i);
                break;
            }
        if (! m.hasNote() || (std::abs (m.offset (speed) - c.nudge) < kOnRow && sameKind (m, c)))
        {
            if (isRetrigContinuation (row, lane))                       // a new note ends the roll that ran through here
                for (int r = row + 1; r < rows && isRetrigContinuation (r, lane); ++r) at (r, lane).clear();
            m = c;
            return row + (double) c.nudge;
        }

        // Two notes: the one nearest to the row is shown. One with an effect has to stay in the cell.
        const bool swap = m.effect == 0 || m.delayTicks() > 0 ? c.effect != 0 || nearer (c, m, speed) : false;
        if (swap)
        {
            Cell old = m;
            old.nudge = (float) m.offset (speed);
            m = c;
            addExtra (row, lane, old);
        }
        else addExtra (row, lane, c);
        return row + (double) c.nudge;
    }

    void remove (const Event& e)
    {
        if (e.extra >= 0) { if (e.extra < (int) extras.size()) extras.erase (extras.begin() + e.extra); return; }
        at (e.row, e.lane).clear();
        tidy (e.row, e.lane);
    }

    // After a cell was edited: an emptied cell shows the next note it holds, and a cell without a note has no nudge.
    void tidy (int row, int lane)
    {
        auto& c = at (row, lane);
        if (c.hasNote()) return;
        const auto [first, count] = extrasAt (row, lane);
        if (count == 0) { c.nudge = 0; return; }
        int best = first;
        for (int i = first + 1; i < first + count; ++i)
            if (nearer (extras[(size_t) i].cell, extras[(size_t) best].cell, 1)) best = i;
        c = extras[(size_t) best].cell;
        extras.erase (extras.begin() + best);
    }

    // The last row may hold notes that are nearer to the row after it. Once there is such a row, they move there.
    void tidyRows (int speed)
    {
        std::vector<Event> far;
        for (const auto& e : events (speed)) if (e.row < rows - 1 && e.cell.nudge > 0.5f + 1.0e-5f) far.push_back (e);
        for (auto e = far.rbegin(); e != far.rend(); ++e) if (e->extra >= 0) remove (*e);       // from the end, so the numbers stay right
        for (const auto& e : far) if (e.extra < 0) remove (e);
        for (const auto& e : far) put (e.lane, e.time, e.cell, speed);
    }

    // Insert / delete a row in one channel, like IT's Ins / Del keys.
    void insertRow (int row, int lane, int speed)
    {
        for (int r = rows - 1; r > row; --r) at (r, lane) = at (r - 1, lane);
        if (row < rows) at (row, lane).clear();
        for (auto& e : extras) if (e.lane == lane && e.row >= row) ++e.row;
        extras.erase (std::remove_if (extras.begin(), extras.end(), [this, lane] (const Extra& e) { return e.lane == lane && e.row == rows; }), extras.end());
        std::sort (extras.begin(), extras.end(), before);
        tidyRows (speed);
    }
    void deleteRow (int row, int lane, int speed)
    {
        for (int r = row; r < rows - 1; ++r) at (r, lane) = at (r + 1, lane);
        at (rows - 1, lane).clear();
        extras.erase (std::remove_if (extras.begin(), extras.end(), [row, lane] (const Extra& e) { return e.lane == lane && e.row == row; }), extras.end());
        for (auto& e : extras) if (e.lane == lane && e.row > row && e.row < rows) --e.row;
        std::sort (extras.begin(), extras.end(), before);
        tidyRows (speed);
    }

    //--------------------------------------------------------------------------
    // Change rows per beat while keeping every note at its musical time. The
    // pattern length is scaled so it covers the same number of beats. A note that
    // falls on a tick between two rows becomes an SDx note delay, as in IT; any
    // other one keeps its exact time as a nudge. A retriggered note keeps its
    // retrigger rate in real time (to the nearest tick), and gets Q on following
    // rows if its retriggers no longer fit in one row.
    static Pattern requantized (const Pattern& src, int newRowsPerBeat, int speed)
    {
        Pattern dst;
        dst.rowsPerBeat = juce::jlimit (1, 64, newRowsPerBeat);
        dst.beatsPerBar = src.beatsPerBar;
        dst.rows = juce::jlimit (1, kMaxRows,
                                 (int) std::lround ((double) src.rows * dst.rowsPerBeat / src.rowsPerBeat));
        const double scale = (double) dst.rowsPerBeat / src.rowsPerBeat;

        for (const auto& e : src.events (speed))       // Q rows without a note are rebuilt below
        {
            const auto& c = e.cell;
            const double time = e.time * scale;
            if (time > dst.rows - 1.0e-6) continue;    // the pattern got shorter than its music

            // How far does this note's retrigger run? (its own row plus any Q rows after it)
            int chainEnd = e.row;
            if (c.hasHit() && e.extra < 0)
                while (chainEnd + 1 < src.rows && src.isRetrigContinuation (chainEnd + 1, e.lane)) ++chainEnd;
            const int srcEvery = c.retrigTicks() > 0 ? c.retrigTicks()
                               : chainEnd > e.row ? src.at (e.row + 1, e.lane).retrigTicks() : 0;
            const int srcMode  = c.retrigTicks() > 0 ? c.retrigVolMode()
                               : chainEnd > e.row ? src.at (e.row + 1, e.lane).retrigVolMode() : 0;

            if (c.hasHit() && srcEvery > 0)
            {
                const int every = juce::jlimit (1, 15, (int) std::lround (srcEvery * scale));
                Cell nc = c;
                nc.setRetrig (every, srcMode);
                const int row = (int) std::floor (dst.put (e.lane, time, nc, speed) + 0.5 - 1.0e-6);

                // Continue with Q on the rows the retriggers now spill into.
                const double endBeat = (double) (chainEnd + 1) / src.rowsPerBeat;
                const int lastRow = (int) std::ceil (endBeat * dst.rowsPerBeat - 1.0e-9) - 1;
                for (int rr = row + 1; rr <= lastRow && rr < dst.rows; ++rr)
                {
                    if (! dst.at (rr, e.lane).isEmpty()) break;
                    dst.at (rr, e.lane).setRetrig (every, srcMode);
                }
                continue;
            }

            const double ticks = time * speed;
            const long tick = std::lround (ticks);
            const int row = (int) (tick / speed), delay = (int) (tick % speed);
            if (delay > 0 && delay <= 15 && std::abs (ticks - (double) tick) < 1.0e-4 && row < dst.rows
                && (c.effect == 0 || c.delayTicks() > 0) && dst.at (row, e.lane).isEmpty())
            {
                Cell nc = c;
                nc.nudge = 0; nc.effect = 0; nc.param = 0;
                nc.setDelay (delay);
                dst.at (row, e.lane) = nc;
            }
            else dst.put (e.lane, time, c, speed);
        }
        return dst;
    }

private:
    static constexpr float kOnRow = 1.0e-4f;   // nearer than this to the row is on the row

    static bool sameKind (const Cell& a, const Cell& b) noexcept { return a.hasHit() == b.hasHit(); }
    static bool nearer (const Cell& a, const Cell& b, int speed) noexcept      // hits before cuts and offs, then the one nearest to the row
    {
        if (a.hasHit() != b.hasHit()) return a.hasHit();
        return std::abs (a.offset (speed)) < std::abs (b.offset (speed)) - 1.0e-6;
    }
    void addExtra (int row, int lane, Cell c)
    {
        c.effect = 0; c.param = 0;
        const Extra e { row, lane, c };
        extras.insert (std::upper_bound (extras.begin(), extras.end(), e, before), e);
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

// Everything one row of one channel plays between two times (in rows): calls
// f (time, event, tick, extra). tick says which tick of the row it stands for, so a
// nudged hit keeps its place in the song, and with it the way it varies. extra is 0
// for the cell itself and 1, 2... for the extra notes in it.
template <typename F>
inline void eventsOfRow (const Pattern& p, int row, int lane, int speed, double from, double to, F&& f) noexcept
{
    auto send = [&] (double time, const TickEvent& ev, int tick, int extra) { if (time >= from && time < to) f (time, ev, tick, extra); };
    auto of = [] (const Cell& c)
    {
        TickEvent ev;
        if (c.hasHit())              { ev.kind = TickEvent::Note; ev.vol = c.vol(); ev.note = c.note; }
        else if (c.note == kNoteCut) ev.kind = TickEvent::Cut;
        else if (c.note == kNoteOff) ev.kind = TickEvent::Off;
        return ev;
    };

    if (! p.extras.empty())
    {
        const auto [first, count] = p.extrasAt (row, lane);
        for (int i = 0; i < count; ++i)
            send (row + (double) p.extras[(size_t) (first + i)].cell.nudge, of (p.extras[(size_t) (first + i)].cell), 0, i + 1);
    }

    const Cell& c = p.at (row, lane);
    const int d = c.delayTicks();
    if (c.hasNote() && d < speed)   // IT: a delay >= speed never plays
        send (row + c.offset (speed), of (c), d, 0);

    // Retrigger. A row without Q never retriggers. A Q row without a note
    // continues the note above, as long as every row in between also has Q.
    if (c.retrigTicks() <= 0 || c.isCutOrOff()) return;
    int origin = row;
    if (! c.hasHit())
    {
        origin = -1;
        for (int r = row - 1; r >= juce::jmax (0, row - kMaxRetrigChain); --r)
        {
            const auto& pc = p.at (r, lane);
            if (pc.hasHit()) { origin = r; break; }
            if (pc.retrigTicks() <= 0 || pc.isCutOrOff()) return;
        }
        if (origin < 0) return;
    }

    const auto& oc = p.at (origin, lane);
    if (oc.delayTicks() >= speed) return;
    if (row + (double) oc.nudge >= to || row + 1 + (double) oc.nudge <= from) return;   // nothing of this row falls in here
    int v = oc.vol(), counter = 0;
    for (int t = origin * speed + oc.delayTicks() + 1; t < (row + 1) * speed; ++t)      // a nudged roll moves as a whole
    {
        const auto& rc = p.at (t / speed, lane);
        ++counter;
        if (rc.retrigTicks() > 0 && counter >= rc.retrigTicks())
        {
            counter = 0;
            v = applyRetrigVolume (v, rc.retrigVolMode());
            if (t < row * speed) continue;
            TickEvent ev; ev.kind = TickEvent::Note; ev.vol = v; ev.note = oc.note;
            send ((double) t / speed + (double) oc.nudge, ev, t - row * speed, 0);
        }
    }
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
                    if (c.nudge != 0.0f) h.setProperty ("o", c.nudge, nullptr);
                    pt.appendChild (h, nullptr);
                }
            for (const auto& e : p.extras)
            {
                if (e.row >= p.rows) continue;
                juce::ValueTree h ("Extra");
                h.setProperty ("r", e.row, nullptr);
                h.setProperty ("c", e.lane, nullptr);
                h.setProperty ("n", (int) e.cell.note, nullptr);
                h.setProperty ("i", (int) e.cell.instrument, nullptr);
                h.setProperty ("v", (int) e.cell.volume, nullptr);
                h.setProperty ("o", e.cell.nudge, nullptr);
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
                Cell c;
                const int n = h.getProperty ("n", -1);
                c.note       = (int16_t) ((n >= 0 && n <= 119) || n == kNoteCut || n == kNoteOff ? n : -1);
                c.instrument = (uint8_t) juce::jlimit (0, 99, (int) h.getProperty ("i", 0));
                c.volume     = (int8_t)  juce::jlimit (-1, 64, (int) h.getProperty ("v", -1));
                c.effect     = (uint8_t) juce::jlimit (0, 26, (int) h.getProperty ("fx", 0));
                c.param      = (uint8_t) juce::jlimit (0, 255, (int) h.getProperty ("fp", 0));
                const float o = h.getProperty ("o", 0.0f);
                c.nudge      = c.hasNote() && std::isfinite (o) ? juce::jlimit (-0.5f, 1.0f, o) : 0.0f;
                if (r + c.nudge < 0) c.nudge = 0;
                if (h.hasType ("Extra")) { if (c.hasNote()) p.extras.push_back ({ r, l, c }); }
                else p.at (r, l) = c;
            }
            std::sort (p.extras.begin(), p.extras.end(), Pattern::before);
            s.patterns.push_back (std::move (p));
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
