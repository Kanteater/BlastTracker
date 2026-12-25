// Piano roll test: drives the real processor and the real view with made-up mouse and key
// events, then checks the pattern and what plays. Also writes pictures of the view.
// Build: see Tests/run_roll_test.sh
#include <JuceHeader.h>
#include "../Source/PluginProcessor.h"

// The library has its own copy of the view, inside the editor window, and it may be an older
// one. With names of its own, the view tested here is always the one in the source file.
#include "../Source/Colours.h"
#define PianoRollView PianoRollUnderTest
#define roll rollUnderTest
#include "../Source/PianoRollView.h"

static int failures = 0;
static void check (bool ok, const juce::String& what)
{
    std::cout << (ok ? "PASS  " : "FAIL  ") << what << std::endl;
    if (! ok) ++failures;
}

using Mods = juce::ModifierKeys;
using Notes = std::vector<pt::roll::Note>;

struct Hands     // the mouse and the keyboard
{
    PianoRollView& v;
    juce::Point<float> from;

    juce::MouseEvent event (juce::Point<float> p, int mods, int clicks = 1) const
    {
        const auto now = juce::Time::getCurrentTime();
        return { juce::Desktop::getInstance().getMainMouseSource(), p, Mods (mods), 0.5f, 0, 0, 0, 0, &v, &v, now, from, now, clicks, p.getDistanceFrom (from) > 4 };
    }
    void down (juce::Point<float> p, int mods = 0) { from = p; v.mouseDown (event (p, mods | Mods::leftButtonModifier)); }
    void move (juce::Point<float> p, int mods = 0) { v.mouseDrag (event (p, mods | Mods::leftButtonModifier)); }
    void up (juce::Point<float> p, int mods = 0)   { v.mouseUp (event (p, mods | Mods::leftButtonModifier)); }
    void click (juce::Point<float> p, int mods = 0) { down (p, mods); up (p, mods); }
    void rightClick (juce::Point<float> p) { from = p; const auto e = event (p, Mods::rightButtonModifier); v.mouseDown (e); v.mouseUp (e); }
    void doubleClick (juce::Point<float> p) { click (p); click (p); v.mouseDoubleClick (event (p, Mods::leftButtonModifier, 2)); }
    void drag (juce::Point<float> a, juce::Point<float> b, int mods = 0, int steps = 7)
    {
        down (a, mods);
        for (int i = 1; i <= steps; ++i) move (a + (b - a) * ((float) i / (float) steps), mods);
        up (b, mods);
    }
    bool key (int code, int mods = 0, juce::juce_wchar ch = 0) { return v.keyPressed (juce::KeyPress (code, Mods (mods), ch)); }
};

struct FakeHost : juce::AudioPlayHead
{
    double ppq = 0; bool playing = true;
    juce::Optional<PositionInfo> getPosition() const override
    {
        PositionInfo p; p.setBpm (120.0); p.setPpqPosition (ppq); p.setIsPlaying (playing); return p;
    }
};

struct Rig
{
    PIGTrackerAudioProcessor p;
    FakeHost host;
    juce::Component window;
    PianoRollView v { p };
    Hands h { v, {} };

    Rig()
    {
        window.setSize (1180, 480);
        window.addAndMakeVisible (v);
        v.setBounds (window.getLocalBounds());
        p.setPlayHead (&host);
        clear();
    }
    void clear() { p.changePattern ([] (pt::Pattern& pat) { pat.clearAll(); }); p.rollPitch = false; p.rollSnap = true; p.rollBars = 2; p.selectedLane = 0; v.refresh(); }

    // Where things are, worked out here on its own: 96 px of names, 28 + 18 px above, 76 + 10 below, 14 px margin on the right
    float rowW() const { return (1180.0f - 96 - 14 - (p.rollPitch ? 10 : 0)) / (float) (p.pattern().rowsPerBar() * p.rollBars); }
    float laneH() const { return (480.0f - 46 - 76 - 10) / (float) p.numLanes(); }
    juce::Point<float> at (double row, int lane) const { return { 96.0f + (float) (row - v.firstRowShown()) * rowW(), 46.0f + ((float) lane + 0.5f) * laneH() }; }
    // The middle of the block of a note at this time
    juce::Point<float> on (double row, int lane) const { return at (row + 0.4, lane); }

    Notes notes() const { return pt::roll::read (p.pattern(), p.song().speed, p.numLanes()); }
    void put (double t, int lane, int vol = 64, int note = 60) { p.changePattern ([&] (pt::Pattern& pat) { pt::Cell c; c.note = (int16_t) note; c.volume = (int8_t) vol; c.instrument = (uint8_t) (lane + 1); pat.put (lane, t, c, p.song().speed); }); }
    void putOff (double t, int lane) { p.changePattern ([&] (pt::Pattern& pat) { pt::Cell c; c.note = pt::kNoteOff; pat.put (lane, t, c, p.song().speed); }); }

    juce::String text() const        // the whole pattern in short: "lane:time" with "-end" for set lengths, "!" for leftovers
    {
        std::vector<pt::roll::Stray> s;
        juce::StringArray a;
        for (const auto& n : pt::roll::read (p.pattern(), p.song().speed, p.numLanes(), &s))
            a.add (juce::String (n.lane) + ":" + juce::String (n.time, 3) + (n.hasEnd ? "-" + juce::String (n.end, 3) : juce::String()));
        for (const auto& x : s) a.add ("!" + juce::String (x.lane) + ":" + juce::String (x.time, 3));
        return a.joinIntoString (" ");
    }
    void is (const juce::String& wanted, const juce::String& what) { const auto t = text(); check (t == wanted, what + (t == wanted ? juce::String() : "   got [" + t + "] wanted [" + wanted + "]")); }

    // The drag just made must be one step to undo, and undo must bring back exactly what was there.
    void undoes (const pt::Pattern& before, const juce::String& what)
    {
        const auto after = p.pattern();
        const bool u = p.undo(); v.refresh();
        const bool same = p.pattern() == before;
        const bool r = p.redo(); v.refresh();
        check (u && same && r && p.pattern() == after, what + ": one undo brings back exactly the pattern from before, redo the new one");
    }
};

//==============================================================================
static void mouseTests()
{
    Rig r; auto& h = r.h; auto& p = r.p;
    const int alt = Mods::altModifier, cmd = Mods::commandModifier, shift = Mods::shiftModifier;

    auto b = p.pattern();
    h.click (r.at (4.6, 1));
    r.is ("1:4.000", "Click: new note on the row under the mouse");
    check (r.notes()[0].cell.vol() == 64 && r.notes()[0].cell.note == 60 && r.notes()[0].cell.instrument == 2, "  strength 64, own pitch, the lane's instrument");
    check (p.selectedLane == 1, "  and its lane is selected");
    r.undoes (b, "New note");

    h.down (r.on (4, 1)); h.move (r.on (4, 1) + juce::Point<float> (2, 1)); h.up (r.on (4, 1) + juce::Point<float> (2, 1));
    r.is ("1:4.000", "A click with a shaky hand (2 px) moves nothing");

    b = p.pattern();
    h.drag (r.on (4, 1), r.on (9.3, 3));
    r.is ("3:9.000", "Drag with snap: to the nearest row, on another lane");
    check (r.notes()[0].cell.instrument == 4, "  with that lane's instrument");
    r.undoes (b, "Move");

    b = p.pattern();
    h.drag (r.on (9, 3), r.on (12.37, 3), alt);
    check (std::abs (r.notes()[0].time - 12.37) < 0.02, "Drag with Alt: goes anywhere (" + juce::String (r.notes()[0].time, 4) + ")");
    r.undoes (b, "Free move");

    p.rollSnap = false; r.v.refresh();
    h.drag (r.on (r.notes()[0].time, 3), r.on (r.notes()[0].time + 3.3, 3), alt);
    check (r.notes()[0].time == std::round (r.notes()[0].time), "Snap off and Alt: snaps");
    p.rollSnap = true; r.clear();

    // By exactly 1 %
    r.put (8, 0); r.v.refresh();
    h.click (r.on (8, 0));
    b = p.pattern();
    for (int i = 0; i < 6; ++i) h.key (juce::KeyPress::leftKey, alt);
    check (std::abs (r.notes()[0].time - 7.94) < 1.0e-6 && p.pattern().at (8, 0).percent() == -6, "Alt+Left six times: 6 % early, kept in row 8");
    for (int i = 0; i < 6; ++i) h.key (juce::KeyPress::rightKey, alt);
    check (p.pattern() == b, "Alt+Right six times: exactly back on the row");
    h.key (juce::KeyPress::rightKey);
    r.is ("0:9.000", "Right: one row later");

    // Moving a note up or down keeps its exact time, even with snap
    r.clear(); r.put (4.06, 0); r.v.refresh();
    h.drag (r.on (4.06, 0), r.on (4.06, 2) + juce::Point<float> (1.5f, 0));
    r.is ("2:4.060", "Straight down to another lane with snap on: keeps its 6 %");

    // A group
    r.clear(); r.put (4, 0); r.put (6.2, 1); r.put (12, 2); r.put (12, 4); r.v.refresh();
    h.drag (r.at (3.5, 0) - juce::Point<float> (0, 15), r.at (8, 1), cmd);
    b = p.pattern();
    h.drag (r.on (6.2, 1), r.on (9.1, 2));
    r.is ("1:6.800 2:9.000 2:12.000 4:12.000", "Two notes picked with a box move together: the grabbed one snaps, the spacing stays");
    r.undoes (b, "Group move");
    r.v.refresh();
    h.click (r.on (6.8, 1)); h.click (r.on (12, 4), shift);
    h.key (juce::KeyPress::leftKey);
    r.is ("1:5.800 2:9.000 2:12.000 4:11.000", "Shift-click adds a note; Left moves both");
    h.click (r.on (5.8, 1), shift); h.key (juce::KeyPress::deleteKey);
    r.is ("1:5.800 2:9.000 2:12.000", "Shift-click again takes it out; Delete deletes the rest");
    h.click (r.on (2.5, 2), cmd);
    h.key ('A', cmd); for (int i = 0; i < 9; ++i) h.key (juce::KeyPress::leftKey);
    r.is ("1:0.800 2:4.000 2:7.000", "A group stops as a whole at the start of the pattern");
    h.drag (r.on (4, 2), r.at (-3, 7), alt);
    r.is ("6:0.000 7:3.200 7:6.200", "Dragged past the corner: also as a whole");

    // Two on the same place
    r.clear(); r.put (4, 0); r.put (8, 0, 30); r.put (12, 0); r.v.refresh();
    b = p.pattern();
    h.down (r.on (4, 0)); h.move (r.on (6, 0)); h.move (r.on (8, 0)); h.move (r.on (10, 0));
    r.is ("0:8.000 0:10.000 0:12.000", "Dragged across another note: that one is still there");
    h.move (r.on (8, 0)); h.up (r.on (8, 0));
    r.is ("0:8.000 0:12.000", "Released on it: replaces it");
    check (r.notes()[0].cell.vol() == 64, "  with its own strength");
    r.undoes (b, "Replacing a note");

    // Undo in the middle of a drag, and somebody else's change
    r.clear(); r.put (4, 0); r.put (6, 1); r.v.refresh();
    b = p.pattern();
    h.down (r.on (4, 0)); h.move (r.on (10, 0));
    p.undo(); r.v.refresh();
    h.move (r.on (13, 0)); h.up (r.on (13, 0));
    check (p.pattern() == b, "Undo during a drag: the rest of the drag does nothing");
    h.down (r.on (4, 0)); h.move (r.on (10, 0));
    p.editCell (20, 3, [] (pt::Cell& c) { c.note = 60; });
    h.move (r.on (13, 0)); h.up (r.on (13, 0));
    r.is ("0:10.000 1:6.000 3:20.000", "The pattern changes during a drag: that change stays and the drag ends");

    h.rightClick (r.on (10, 0));
    r.is ("1:6.000 3:20.000", "Right-click deletes");
    h.rightClick (r.at (25, 5));
    r.is ("1:6.000 3:20.000", "Right-click on nothing does nothing");
}

static void endTests()
{
    Rig r; auto& h = r.h; auto& p = r.p;
    const int alt = Mods::altModifier;
    const auto edge = [&] (double t, int lane) { return r.at (t, lane) - juce::Point<float> (2, 0); };

    r.put (4, 0); r.put (12, 0); r.v.refresh();
    auto b = p.pattern();
    h.drag (edge (5, 0), r.at (7.1, 0));
    r.is ("0:4.000-7.000 0:12.000", "Dragging the right edge sets an end");
    check (p.pattern().at (7, 0).note == pt::kNoteOff, "  the tracker shows it as === in row 7");
    r.undoes (b, "Setting an end");
    h.drag (edge (7, 0), r.at (9.37, 0) - juce::Point<float> (2, 0), alt);
    check (std::abs (r.notes()[0].end - 9.37) < 1.0e-3, "With Alt the end goes anywhere (" + juce::String (r.notes()[0].end, 3) + ")");
    b = p.pattern();
    h.drag (edge (9.37, 0), r.at (20, 0));
    r.is ("0:4.000-11.990 0:12.000", "It can't go past the next hit");
    h.drag (edge (11.99, 0), r.at (1, 0));
    r.is ("0:4.000-5.000 0:12.000", "Nor before the note itself");

    b = p.pattern();
    h.drag (r.at (4.4, 0), r.at (6.4, 0));
    r.is ("0:6.000-7.000 0:12.000", "Moving a note takes its end along");
    r.undoes (b, "Moving a note with an end");
    h.drag (r.at (6.4, 0), r.at (6.4, 2));
    r.is ("0:12.000 2:6.000-7.000", "  also to another lane, nothing is left behind");
    b = p.pattern();
    h.doubleClick (r.at (6.4, 2));
    r.is ("0:12.000 2:6.000", "Double-click: rings out again");
    r.undoes (b, "Ringing out");

    r.clear(); r.put (4, 0); r.putOff (8, 0); r.put (10, 0); r.putOff (14, 0); r.v.refresh();
    b = p.pattern();
    h.click (r.at (4.5, 0)); h.key (juce::KeyPress::backspaceKey);
    r.is ("0:10.000-14.000", "Delete takes the note's own end, and only that one");
    p.undo(); r.v.refresh();

    p.changePattern ([] (pt::Pattern& pat) { pat.at (9, 0).note = pt::kNoteOff; }); r.v.refresh();
    h.doubleClick (r.at (4.5, 0));
    r.is ("0:4.000 0:10.000-14.000", "Double-click also clears a second off after the first");
    p.undo(); p.undo(); r.v.refresh();

    // Another note into a long one
    h.drag (r.at (10.4, 0), r.at (6.4, 0));
    r.is ("0:4.000-5.990 0:6.000-10.000", "A note moved into a longer one ends that one");
    p.undo(); r.v.refresh(); check (p.pattern() == b, "  and undo");
    h.drag (r.at (10.4, 0), r.at (8.4, 0));
    r.is ("0:4.000-7.990 0:8.000-12.000", "A note moved right onto the other one's end: both keep their length");
    p.undo(); r.v.refresh();
    h.drag (r.at (4.4, 0), r.at (8.4, 0));
    r.is ("0:8.000-9.990 0:10.000-14.000", "A long note moved up to the next one gets shorter");
    p.undo(); r.v.refresh();
    h.drag (r.at (4.4, 0), r.at (12.4, 0));
    r.is ("0:10.000-11.990 0:12.000-16.000", "A long note moved past the next one, into it");
    p.undo(); r.v.refresh();

    // The end of the pattern
    r.clear(); r.put (28, 0); r.putOff (31, 0); p.setPatternRows (32); r.v.refresh();
    b = p.pattern();
    h.drag (r.at (28.4, 0), r.at (31.4, 0));
    r.is ("0:31.000-31.999", "Moved to the last row: the end stays inside the pattern");
    r.undoes (b, "Moving to the last row");
    h.drag (r.at (31.4, 0), r.at (31.9, 0), alt);
    check (r.notes().size() == 1 && r.notes()[0].time > 31.4 && r.text().indexOf ("!") < 0, "Late in the last row, without snap (" + r.text() + ")");
    h.key ('a', Mods::commandModifier); h.key (juce::KeyPress::rightKey);
    check (r.notes().size() == 1 && r.notes()[0].time < 32, "Right on the last row does nothing");
    h.key (juce::KeyPress::deleteKey);
    r.is ("", "Deleting it leaves nothing behind");

    // A leftover off can be deleted
    r.putOff (10, 3); r.v.refresh();
    r.is ("!3:10.000", "An off without a note");
    h.rightClick (r.at (10, 3));
    r.is ("", "  goes with a right-click");
}

static void otherTests()
{
    Rig r; auto& h = r.h; auto& p = r.p;
    const int alt = Mods::altModifier, cmd = Mods::commandModifier;

    // Two notes in one row
    r.put (4.1, 1, 64); r.put (7, 1, 20); r.v.refresh();
    auto b = p.pattern();
    h.drag (r.on (7, 1), r.on (4.42, 1), alt);
    check (r.notes().size() == 2 && std::abs (p.pattern().at (4, 1).nudge - 0.1f) < 1.0e-5f && p.pattern().at (4, 1).vol() == 64
           && p.pattern().extras.size() == 1 && p.pattern().extras[0].cell.vol() == 20, "Two notes in row 4: the tracker's cell has the nearest one, the other is an extra");
    r.undoes (b, "Two notes in one row");
    h.drag (r.at (r.notes()[1].time + 0.5, 1), r.at (4.52, 1), alt);
    check (p.pattern().at (4, 1).vol() == 20 && p.pattern().extras.size() == 1 && p.pattern().extras[0].cell.vol() == 64, "Dragged nearer to the row than the other one: they swap");

    // Strength
    r.clear(); r.put (2, 0, 64); r.put (6, 0, 40); r.v.refresh();
    b = p.pattern();
    const auto bar = [&] (double t) { return juce::Point<float> (r.at (t, 0).x + 2, 440.0f); };
    h.drag (bar (6), bar (6) - juce::Point<float> (0, 17));
    check (r.notes()[1].cell.vol() == 56 && r.notes()[0].cell.vol() == 64, "Strength: 17 px up of 68 is a quarter of the range");
    r.undoes (b, "Strength");
    h.key ('A', cmd);
    b = p.pattern();
    h.drag (bar (2), bar (2) + juce::Point<float> (0, 34));
    check (r.notes()[0].cell.vol() == 32 && r.notes()[1].cell.vol() == 24, "  the selected notes change together");
    r.undoes (b, "Strength of two notes");
    h.click (bar (2));
    h.click (r.at (10.5, 0));
    check (r.notes()[2].cell.vol() == 32, "  a new note gets the strength of the last one touched");

    // Back on the grid
    r.clear(); r.put (4.1, 0); r.put (4.4, 0); r.put (7.8, 0); r.putOff (9.7, 0); r.v.refresh();
    h.key ('A', cmd);
    b = p.pattern();
    h.key ('q', 0, 'q');
    r.is ("0:4.000 0:4.400 0:8.000-10.000", "Q: back on the grid. Of two notes for one row the nearest goes there, the other stays");
    r.undoes (b, "Q");

    // Rolls
    r.clear();
    p.changePattern ([] (pt::Pattern& pat) { for (int i = 4; i < 7; ++i) pat.at (i, 1).setRetrig (3); pat.at (4, 1).note = 60; pat.at (4, 1).volume = 50; });
    r.v.refresh();
    check (r.notes().size() == 1 && r.notes()[0].repeats.size() == 5, "A roll over three rows: five repeats");
    b = p.pattern();
    h.drag (r.on (4, 1), r.on (9.25, 2), alt);
    check (r.notes().size() == 1 && r.notes()[0].repeats.size() == 5 && p.pattern().at (9, 2).retrigTicks() == 3 && p.pattern().isRetrigContinuation (11, 2)
           && p.pattern().at (4, 1).isEmpty() && p.pattern().at (5, 1).isEmpty() && p.pattern().at (6, 1).isEmpty(), "  moves with all its rows");
    r.undoes (b, "Moving a roll");
    r.put (14, 2); r.v.refresh();
    p.changePattern ([] (pt::Pattern& pat) { pat.at (14, 2).setRetrig (2); });
    r.v.refresh();
    const auto two = p.pattern();
    h.down (r.on (r.notes()[0].time, 2)); h.move (r.on (13, 2), alt); const auto near = p.pattern(); h.move (r.on (14.3, 2), alt); h.up (r.on (14.3, 2), alt);
    check (p.pattern() == near && ! (near == two), "  one roll can't share a cell with another: it waits where it was");
    p.undo(); r.v.refresh();
    h.click (r.on (r.notes()[0].time, 2)); h.key (juce::KeyPress::deleteKey);
    check (r.notes().size() == 1 && p.pattern().at (10, 2).isEmpty() && p.pattern().at (11, 2).isEmpty(), "  is deleted with all its rows");
    r.clear();
    p.changePattern ([] (pt::Pattern& pat) { for (int i = 4; i < 9; ++i) pat.at (i, 1).setRetrig (3); pat.at (4, 1).note = 60; });
    r.v.refresh();
    h.drag (r.at (5, 1) - juce::Point<float> (2, 0), r.at (6, 1));
    check (r.notes()[0].hasEnd && r.notes()[0].end == 6.0 && r.notes()[0].repeats.size() == 3, "  gets an end: nothing repeats after it");

    // Tick delays from the tracker stay as they are when only the strength changes
    r.clear();
    p.changePattern ([] (pt::Pattern& pat) { auto& c = pat.at (4, 0); c.note = 60; c.volume = 40; c.setDelay (3); });
    r.v.refresh();
    r.is ("0:4.500", "A tick delay shows at its real place");
    h.drag (bar (4.5), bar (4.5) - juce::Point<float> (0, 17));
    check (p.pattern().at (4, 0).delayTicks() == 3 && p.pattern().at (4, 0).vol() == 56, "  and survives a change of strength");
    h.drag (r.on (4.5, 0), r.on (5.6, 0), alt);
    check (std::abs (r.notes()[0].time - 5.6) < 0.01 && p.pattern().extras.empty(), "  and can be moved");

    // Pitch
    r.clear(); r.put (4, 2, 64, 63); r.put (8, 0); r.v.refresh();
    h.from = { 40, 46 + 2.5f * r.laneH() };
    h.doubleClick (h.from);
    check (p.rollPitch && p.selectedLane == 2, "Double-click on a lane's name opens it in Pitch");
    r.v.showAt (4, 2);
    b = p.pattern();
    h.key (juce::KeyPress::downKey); h.key (juce::KeyPress::downKey);
    check (r.notes()[1].cell.note == 61, "Down twice: two semitones lower");
    const auto findY = [&]     // the row of a pitch: where a click makes a note of that pitch
    {
        for (float y = 53; y < 390; y += 14)
        {
            const auto keep = p.pattern();
            h.click ({ r.at (20.5, 0).x, y });
            int got = -1;
            for (const auto& n : r.notes()) if (n.lane == 2 && n.time == 20) got = n.cell.note;
            if (got == 61) return y;
            p.undo(); r.v.refresh();
        }
        return -1.0f;
    };
    const float y61 = findY();
    check (y61 > 0, "A click in Pitch makes a note of that row's pitch");
    h.drag ({ r.at (20.5, 0).x, y61 }, { r.at (22.5, 0).x, y61 - 42 });
    bool there = false;
    for (const auto& n : r.notes()) there = there || (n.lane == 2 && n.time == 22 && n.cell.note == 64);
    check (there, "Dragged two rows right and three keys up");
    h.key ('A', cmd); h.key (juce::KeyPress::deleteKey);
    r.is ("0:8.000", "Cmd+A in Pitch only takes the selected lane");

    // Keys for the editor window
    const int shift = Mods::shiftModifier;
    check (! h.key (juce::KeyPress::F5Key) && ! h.key (juce::KeyPress::F8Key) && ! h.key ('Z', cmd) && ! h.key ('Z', cmd | shift) && ! h.key (juce::KeyPress::spaceKey) && ! h.key ('q', cmd),
           "F5-F8, Cmd+Z, Cmd+Shift+Z and the rest are left to the editor window");
    p.rollPitch = false; r.v.refresh();
    check (! h.key (juce::KeyPress::upKey), "Up in Drums too");

    // Triplet grids, 200 rows, tiny windows
    p.setRowsPerBeat (3); p.setPatternRows (200); r.clear(); p.rollBars = 16; r.v.refresh();
    r.v.showAt (199, 7);
    check (r.v.firstRowShown() == 8, "200 rows on a triplet grid: scrolls to the end");
    h.click (r.at (199.5, 7));
    r.is ("7:199.000", "  a note in the very last row, 5 px wide");
    h.drag (r.on (199, 7), r.on (120, 7));
    r.is ("7:120.000", "  and moved far away");
    p.setRowsPerBeat (4);
    for (auto s : { juce::Point<int> (0, 0), { 1, 1 }, { 97, 60 }, { 120, 90 }, { 300, 201 }, { 60, 700 } })
    {
        r.v.setSize (s.x, s.y);
        for (bool pitch : { false, true })
        {
            p.rollPitch = pitch; r.v.refresh();
            if (s.x > 0) r.v.createComponentSnapshot (r.v.getLocalBounds());
            h.click ({ s.x * 0.9f, s.y * 0.5f }); h.click ({ s.x * 0.5f, s.y * 0.9f }); h.drag ({ 2, 2 }, { 200, 200 });
        }
    }
    check (true, "Tiny windows: nothing breaks");

    // A pattern full of notes
    p.rollPitch = false; p.rollBars = 16; p.changePattern ([] (pt::Pattern& pat) { pat.rows = 200; for (int row = 0; row < 200; ++row) for (int l = 0; l < 8; ++l) { auto& c = pat.at (row, l); c.note = 60; c.nudge = row > 0 ? 0.03f : 0.0f; } });
    r.v.setSize (1180, 480); r.v.refresh();
    h.key ('A', cmd);
    auto t0 = juce::Time::getMillisecondCounterHiRes();
    h.key (juce::KeyPress::rightKey, alt);
    const double moving = juce::Time::getMillisecondCounterHiRes() - t0;
    t0 = juce::Time::getMillisecondCounterHiRes();
    r.v.createComponentSnapshot (r.v.getLocalBounds());
    check (r.notes().size() == 1600, "1600 notes at once: moving them takes " + juce::String (moving, 0) + " ms, drawing " + juce::String (juce::Time::getMillisecondCounterHiRes() - t0, 0) + " ms (debug build)");
    r.clear();

    // Following the playhead
    p.rollPitch = false; p.rollBars = 1; p.setPatternRows (64); r.v.setSize (1180, 480); r.v.refresh();
    p.playPattern = p.editPatternIndex();
    p.playTime = 2.0; r.v.tick(); p.playTime = 15.99; r.v.tick();
    const bool stays = r.v.firstRowShown() == 0;
    p.playTime = 16.02; r.v.tick();
    check (stays && r.v.firstRowShown() == 16, "The view turns when the playhead gets to its edge");
    p.playTime = 0.1; r.v.tick();
    check (r.v.firstRowShown() == 0, "  and goes back with the loop");
    r.v.follow = false; p.playTime = 20; r.v.tick();
    check (r.v.firstRowShown() == 0, "  but not with Follow off");
}

//==============================================================================
// Thousands of random patterns with ends, rolls, tick delays and shared cells, and random moves in them.
static void randomTests()
{
    juce::Random rnd (4);
    const int speed = 6, lanes = 3;
    int bad = 0, refused = 0;
    juce::String first;
    for (int round = 0; round < 20000; ++round)
    {
        pt::Pattern p;
        p.rows = 12;
        const auto time = [&] { return rnd.nextBool() ? (double) rnd.nextInt (p.rows) : rnd.nextDouble() * p.rows; };
        for (int i = rnd.nextInt (14); --i >= 0;)
        {
            pt::Cell c;
            const int kind = rnd.nextInt (10);
            c.note = (int16_t) (kind < 7 ? 60 + i : kind < 9 ? pt::kNoteOff : pt::kNoteCut);
            if (kind == 0) c.setRetrig (1 + rnd.nextInt (4));
            const int lane = rnd.nextInt (lanes);
            const double t = p.put (lane, time(), c, speed);
            if (kind == 0)
                for (int r = (int) std::ceil (t - 0.5) + 1, n = rnd.nextInt (3); n > 0 && r < p.rows && p.at (r, lane).isEmpty(); ++r, --n) p.at (r, lane).setRetrig (3);
        }
        std::vector<pt::roll::Stray> loose, looseAfter;
        const auto before = pt::roll::read (p, speed, lanes, &loose);
        if (before.empty()) continue;

        const double dt = rnd.nextBool() ? (double) (rnd.nextInt (9) - 4) : rnd.nextDouble() * 6 - 3;
        const int dl = rnd.nextInt (3) - 1;
        const bool remove = rnd.nextInt (5) == 0;
        std::vector<pt::roll::Change> changes;
        std::vector<pt::roll::Note> others;
        for (const auto& n : before)
        {
            const bool fits = n.lane + dl >= 0 && n.lane + dl < lanes && n.time + dt >= 0 && n.time + dt <= p.lastTime();
            if (! fits || rnd.nextBool()) { others.push_back (n); continue; }
            pt::roll::Change c { n, n };
            c.to->lane += dl; c.to->time += dt; c.to->end += dt;
            if (remove) c.to.reset();
            changes.push_back (c);
        }
        auto q = p;
        if (! pt::roll::apply (q, speed, changes)) { ++refused; continue; }
        const auto after = pt::roll::read (q, speed, lanes, &looseAfter);

        juce::String wrong;
        size_t expected = 0;
        const auto has = [&after] (int lane, double t, int note) { return std::any_of (after.begin(), after.end(), [=] (const auto& n) { return n.lane == lane && std::abs (n.time - t) < 1.0e-4 && n.cell.note == note; }); };
        for (const auto& c : changes) if (c.to) { ++expected; if (! has (c.to->lane, c.to->time, c.to->cell.note)) wrong = "a moved note is missing"; }
        for (const auto& o : others)
        {
            const bool replaced = std::any_of (changes.begin(), changes.end(), [&o] (const auto& c) { return c.to && c.to->lane == o.lane && std::abs (c.to->time - o.time) < 1.01e-4; });
            if (replaced) continue;
            ++expected;
            if (! has (o.lane, o.time, o.cell.note)) wrong = "a note that wasn't touched is missing";
        }
        if (after.size() != expected) wrong = "wrong number of notes";
        if (looseAfter.size() > loose.size()) wrong = "a stray off was left behind";
        if (remove)
            for (const auto& o : others) for (const auto& n : after)
                if (n.lane == o.lane && n.cell.note == o.cell.note && std::abs (n.time - o.time) < 1.0e-6 && (n.hasEnd != o.hasEnd || (o.hasEnd && std::abs (n.end - o.end) > 1.0e-4))) wrong = "deleting changed another note's end";
        for (const auto& c : changes)              // keeps its length unless the next hit is in the way
            if (c.to && c.from->hasEnd)
                for (const auto& n : after)
                    if (n.lane == c.to->lane && std::abs (n.time - c.to->time) < 1.0e-4)
                    {
                        const double want = n.time + c.from->end - c.from->time;
                        const auto next = pt::roll::nextHit (q, speed, n.lane, n.time);
                        if (want < next - 0.02 && want < q.lastTime() && c.from->end - c.from->time > 0.8 && (! n.hasEnd || std::abs (n.end - want) > 1.0e-3)) wrong = "a moved note lost its length";
                    }
        if (wrong.isNotEmpty() && ++bad == 1) first = wrong + " (round " + juce::String (round) + ")";
    }
    check (bad == 0, "20000 random moves and deletions: nothing lost, nothing left behind (" + juce::String (refused) + " refused to save a roll)" + (bad ? "   " + juce::String (bad) + " bad, first: " + first : juce::String()));
}

//==============================================================================
static void soundTests()
{
    Rig r; auto& p = r.p; auto& h = r.h;
    const double sr = 48000;
    // A steady tone of half a second, so that both starts and ends can be heard.
    juce::AudioBuffer<float> tone (1, 24000);
    for (int i = 0; i < tone.getNumSamples(); ++i) tone.setSample (0, i, 0.5f);
    const auto f = juce::File (juce::SystemStats::getEnvironmentVariable ("TMPDIR", "/tmp")).getChildFile ("pig_roll_tone.wav");
    f.deleteFile();
    {
        std::unique_ptr<juce::OutputStream> os (f.createOutputStream().release());
        juce::WavAudioFormat fmt;
        if (auto w = fmt.createWriterFor (os, juce::AudioFormatWriterOptions().withSampleRate (sr).withNumChannels (1).withBitsPerSample (32))) w->writeFromAudioSampleBuffer (tone, 0, tone.getNumSamples());
    }
    for (int l = 0; l < 2; ++l) p.loadLaneSample (l, f);
    p.params.getParameter ("sync")->setValueNotifyingHost (1.0f);

    const auto play = [&] (int total)
    {
        p.setRateAndBufferSizeDetails (sr, 512);
        juce::AudioBuffer<float> buf (2, 512); juce::MidiBuffer midi;
        r.host.playing = false; p.processBlock (buf, midi); r.host.playing = true;      // clicking a note played it once
        p.prepareToPlay (sr, 512);
        std::vector<float> out;
        for (int done = 0; done < total; done += 512)
        {
            r.host.ppq = done * 120.0 / 60.0 / sr;
            p.processBlock (buf, midi);
            for (int i = 0; i < 512; ++i) out.push_back (std::abs (buf.getSample (0, i)));
        }
        return out;
    };
    const auto firstSound = [] (const std::vector<float>& a, int from) { for (int i = from; i < (int) a.size(); ++i) if (a[(size_t) i] > 0.01f) return i; return -1; };

    // 120 BPM, 4 rows per beat: a row is 6000 samples
    h.click (r.at (2.5, 0));
    h.key (juce::KeyPress::leftKey, Mods::altModifier);
    auto a = play (60000);
    check (std::abs (firstSound (a, 0) - 11940) <= 2, "1 % early plays 60 samples early (at " + juce::String (firstSound (a, 0)) + ")");
    check (a[30000] > 0.1f, "It rings out");
    h.key (juce::KeyPress::rightKey, Mods::altModifier);
    h.drag (r.at (3, 0) - juce::Point<float> (2, 0), r.at (4, 0));
    a = play (60000);
    check (a[23900] > 0.1f && a[24000 + 2600] < 0.001f, "With an end at row 4 it stops there");
    h.doubleClick (r.at (2.5, 0));
    a = play (60000);
    check (a[30000] > 0.1f, "After a double-click it rings out again");

    // Playing during a drag
    h.down (r.at (2.5, 0)); h.move (r.at (6.5, 0));
    a = play (60000);
    check (std::abs (firstSound (a, 0) - 36000) <= 2, "While dragging, the new place is heard");
    h.up (r.at (6.5, 0));
}

//==============================================================================
static void pictures()
{
    Rig r; auto& p = r.p;
    juce::LookAndFeel_V4 lnf;            // as in the editor window
    lnf.setColourScheme ({ 0xff24201d, 0xff181614, 0xff24201d, 0xff5a3f36, 0xffd8d0c4, 0xffd8a04a, 0xffffffff, 0xff34302c, 0xffd8d0c4 });
    r.window.setLookAndFeel (&lnf);
    const auto dir = juce::File::getCurrentWorkingDirectory().getChildFile ("research/out/kicks/pics");
    dir.createDirectory();
    const auto shoot = [&] (const juce::String& name)
    {
        const auto file = dir.getChildFile ("roll_" + name + ".png");
        file.deleteFile();
        juce::FileOutputStream os (file);
        juce::PNGImageFormat().writeImageToStream (r.window.createComponentSnapshot (r.window.getLocalBounds(), true, 1.0f), os);
        std::cout << "wrote " << file.getFullPathName() << std::endl;
    };

    // A blast beat for two bars, then something slower with toms and long notes
    for (int bar = 0; bar < 2; ++bar)
        for (int i = 0; i < 16; ++i)
        {
            const double loose = ((i * 7 + bar * 3) % 5 - 2) * 0.02;
            if (i % 2 == 0) { r.put (bar * 16 + i, 0, 60 - i % 4 * 3); r.put (bar * 16 + i, 3, i % 4 == 0 ? 56 : 40); }
            else r.put (bar * 16 + i + loose, 1, 50 + (i * 5) % 14);
        }
    r.put (0, 7, 60);
    r.put (31.4, 1, 24); r.put (31.7, 1, 34);
    for (int i = 32; i < 64; i += 8) { r.put (i, 0, 64); r.put (i + 4, 1, 62); r.put (i + 6.06, 0, 48); }
    for (int i = 32; i < 64; i += 2) r.put (i + (i % 4 == 0 ? 0 : 0.08), 3, i % 4 == 0 ? 50 : 34);
    r.put (38, 4, 44); r.putOff (40, 4); r.put (54, 4, 44); r.putOff (55.5, 4);
    r.put (56, 6, 50, 63); r.put (57, 6, 54, 60); r.put (58, 5, 56, 60); r.put (59, 5, 58, 58); r.put (60, 5, 60, 55); r.putOff (62.5, 5);
    r.put (48, 7, 58); r.putOff (51, 7);
    p.changePattern ([] (pt::Pattern& pat) { pat.at (62, 1).note = 60; pat.at (62, 1).volume = 40; pat.at (62, 1).setRetrig (2, 9); pat.at (63, 1).setRetrig (2, 9); });
    r.put (34, 2, 50, 65); r.put (35, 2, 40, 67); r.put (36, 2, 60, 60); r.putOff (37, 2); r.put (41.5, 2, 50, 72); r.putOff (44, 2); r.put (45, 2, 64, 53); r.put (46.33, 2, 48, 55); r.put (47.66, 2, 44, 57);

    p.playPattern = 0;
    for (int bars : { 1, 2, 4, 16 })
    {
        p.rollPitch = false; p.rollBars = bars; p.selectedLane = 1; r.v.refresh();
        p.playTime = 33.5;
        r.v.showAt (bars == 1 ? 56 : 32, 1);
        if (bars == 1) r.v.showAt (59, 5);
        r.v.mouseMove (r.h.event (r.at (bars == 1 ? 59.3 : 36.3, bars == 1 ? 5 : 1), 0));
        shoot ("drums_" + juce::String (bars) + (bars == 1 ? "_bar" : "_bars"));
    }
    for (int bars : { 1, 2, 4 })
    {
        p.rollPitch = true; p.rollBars = bars; p.selectedLane = 2; r.v.refresh();
        r.v.showAt (36, 2);
        shoot ("pitch_" + juce::String (bars) + (bars == 1 ? "_bar" : "_bars"));
    }
    p.rollPitch = false; p.rollBars = 2; r.window.setSize (720, 300); r.v.setBounds (r.window.getLocalBounds()); r.v.refresh();
    r.v.showAt (40, 1);
    shoot ("drums_small");
    r.window.setLookAndFeel (nullptr);
}

int main()
{
    juce::ScopedJuceInitialiser_GUI init;
    mouseTests();
    endTests();
    otherTests();
    randomTests();
    soundTests();
    pictures();
    std::cout << (failures == 0 ? "\nAll passed\n" : "\n" + juce::String (failures) + " FAILED\n") << std::endl;
    return failures;
}
