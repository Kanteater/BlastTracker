#pragma once

// The piano roll: the same pattern as in the step view and the tracker, with every
// note at its exact time. Two layouts: Drums (one row per lane) and Pitch (a keyboard
// for the selected lane, the other lanes faint behind it).
//
// A note rings out unless the next thing on its lane is a cut or an off: that is its
// end, and the tracker shows it as ===. Ends are never kept anywhere else.
//
//   click = new note, drag = move, drag the right edge = set an end, double-click = ring out again
//   right-click = delete, Cmd-drag = select with a box, Shift-click = add to the selection
//   Alt while dragging = the opposite of Snap
//   Delete, Cmd+A, Left / Right (Alt: 1 %), Up / Down (Pitch), Q = back on the grid

#include <JuceHeader.h>
#include <optional>
#include "PluginProcessor.h"
#include "Colours.h"

//==============================================================================
// Notes with their ends and rolls, read from a pattern and put back into it.
namespace pt::roll
{
constexpr double kSame   = 2.0e-5;   // two times nearer than this are the same note
constexpr double kGap    = 0.01;     // an end stays this far (in rows) before the lane's next hit
constexpr double kMinLen = 0.05;     // the shortest set length, in rows

struct Note
{
    int    lane = 0;
    double time = 0;                 // in rows
    Cell   cell;
    std::vector<Cell> tail;          // the Q rows after it that keep its roll going
    std::vector<double> repeats;     // when a roll hits again, counted from the note
    bool   hasEnd = false;           // else it rings out
    double end = 0;
    Cell   endCell;                  // the off or cut that ends it
};

struct Stray { int lane = 0; double time = 0; };   // a cut or off that ends no note

struct Change { std::optional<Note> from, to; };   // no from: a new note. no to: delete it

// All notes of a pattern, lane by lane, each lane in order of time.
inline std::vector<Note> read (const Pattern& p, int speed, int numLanes, std::vector<Stray>* strays = nullptr)
{
    std::vector<Note> out;
    for (int l = 0; l < numLanes; ++l)
    {
        auto ev = p.events (speed, l);
        std::stable_sort (ev.begin(), ev.end(), [] (const Event& a, const Event& b)
        {
            return a.time != b.time ? a.time < b.time : ! a.cell.hasHit() && b.cell.hasHit();   // an end belongs to the note before it
        });
        bool open = false;           // the last note has no end yet
        for (const auto& e : ev)
        {
            if (! e.cell.hasHit())
            {
                if (open) { auto& n = out.back(); n.hasEnd = true; n.end = e.time; n.endCell = e.cell; open = false; }
                else if (strays != nullptr) strays->push_back ({ l, e.time });
                continue;
            }
            Note n;
            n.lane = l; n.time = e.time; n.cell = e.cell;
            if (e.extra < 0)
            {
                for (int r = e.row + 1; r < p.rows && p.isRetrigContinuation (r, l); ++r) n.tail.push_back (p.at (r, l));
                if (n.cell.retrigTicks() > 0 || ! n.tail.empty())
                    for (int r = e.row; r <= e.row + (int) n.tail.size(); ++r)
                        eventsOfRow (p, r, l, speed, -1.0e9, 1.0e9, [&] (double t, const TickEvent& te, int, int extra)
                        {
                            if (extra == 0 && te.kind == TickEvent::Note && t > e.time + 1.0e-6) n.repeats.push_back (t - e.time);
                        });
            }
            out.push_back (std::move (n));
            open = true;
        }
    }
    return out;
}

// Calls f with every note, cut and off of a lane between two times (both included), in no special order.
template <typename F>
inline void between (const Pattern& p, int speed, int lane, double from, double to, F&& f)
{
    const int reach = 2 + 15 / juce::jmax (1, speed);        // a nudge or a tick delay can put it this many rows after its own
    const int last = juce::jmin (p.rows - 1, (int) std::ceil (juce::jmin (to, (double) p.rows)) + 1);
    for (int r = juce::jmax (0, (int) std::floor (juce::jmax (from, 0.0)) - reach); r <= last; ++r)
    {
        if (const auto& c = p.at (r, lane); c.hasNote())
            if (const double t = r + c.offset (speed); t >= from && t <= to) f (Event { t, lane, c, r, -1 });
        if (p.extras.empty()) continue;
        const auto [first, count] = p.extrasAt (r, lane);
        for (int i = first; i < first + count; ++i)
            if (const double t = r + (double) p.extras[(size_t) i].cell.nudge; t >= from && t <= to) f (Event { t, lane, p.extras[(size_t) i].cell, r, i });
    }
}

inline std::optional<Event> find (const Pattern& p, int speed, int lane, double time, bool hit, double within = kSame)
{
    std::optional<Event> best;
    between (p, speed, lane, time - within, time + within, [&] (const Event& e)
    {
        if (e.cell.hasHit() == hit && (! best || std::abs (e.time - time) < std::abs (best->time - time))) best = e;
    });
    return best;
}

// The last hit before a time, and the first thing after one (at the same time a cut or off comes before a hit).
inline std::optional<Event> hitBefore (const Pattern& p, int speed, int lane, double time)
{
    std::optional<Event> best;
    for (double w = 4; ! best; w *= 4)
    {
        between (p, speed, lane, time - w, time, [&] (const Event& e) { if (e.cell.hasHit() && e.time < time - kSame && (! best || e.time > best->time)) best = e; });
        if (time - w < 0) break;
    }
    return best;
}
inline std::optional<Event> nextAfter (const Pattern& p, int speed, int lane, double time, bool hitsOnly)
{
    std::optional<Event> best;
    for (double w = 4; ! best; w *= 4)
    {
        between (p, speed, lane, time, time + w, [&] (const Event& e)
        {
            if (e.time <= time + kSame || (hitsOnly && ! e.cell.hasHit())) return;
            if (! best || e.time < best->time || (e.time == best->time && ! e.cell.hasHit())) best = e;
        });
        if (time + w > p.rows + 1) break;
    }
    return best;
}

inline void takeEnd (Pattern& p, int speed, int lane, double time) { if (auto e = find (p, speed, lane, time, false)) p.remove (*e); }

// Everything up to the lane's next hit goes: a second off after the end would otherwise end this note, or the one before it.
inline void takeEnds (Pattern& p, int speed, const Note& n)
{
    for (auto e = nextAfter (p, speed, n.lane, n.time, false); e && ! e->cell.hasHit(); e = nextAfter (p, speed, n.lane, n.time, false)) p.remove (*e);
}

inline void take (Pattern& p, int speed, const Note& n)
{
    if (n.hasEnd) takeEnds (p, speed, n);
    if (auto e = find (p, speed, n.lane, n.time, true))
    {
        if (e->extra < 0)
            for (int r = e->row + 1; r < p.rows && p.isRetrigContinuation (r, n.lane); ++r) p.at (r, n.lane).clear();
        p.remove (*e);
    }
}

// The earliest end a note can have. The repeats in its own row always play, so a roll ends after them.
inline double minEnd (const Note& n, int speed)
{
    const int every = n.cell.retrigTicks();
    const double last = every > 0 && every < speed ? (double) ((speed - 1) / every * every) / speed + kGap : 0.0;
    return n.time + juce::jmax (kMinLen, last);
}

inline double nextHit (const Pattern& p, int speed, int lane, double time)
{
    const auto e = nextAfter (p, speed, lane, time, true);
    return e ? e->time : 1.0e9;
}

// Gives a note its end, as near to the wanted time as it can be. Without any room the note rings out.
inline void putEnd (Pattern& p, int speed, const Note& n)
{
    const double end = juce::jmin (juce::jmax (n.end, minEnd (n, speed)), nextHit (p, speed, n.lane, n.time) - kGap, p.lastTime());
    if (end < minEnd (n, speed) - 1.0e-9) return;
    for (;;)                                          // nothing else may end the note before that
    {
        const auto e = nextAfter (p, speed, n.lane, n.time, false);
        if (! e || e->cell.hasHit() || e->time > end + kSame) break;
        p.remove (*e);
    }
    p.put (n.lane, end, n.endCell, speed);
    if (auto hit = find (p, speed, n.lane, n.time, true); hit && hit->extra < 0)      // an end inside the first row stops the rest of the roll
        if (auto off = find (p, speed, n.lane, end, false); off && off->row == hit->row)
            for (int r = hit->row + 1; r < p.rows && p.isRetrigContinuation (r, n.lane); ++r) p.at (r, n.lane).clear();
}

// Makes changes to a pattern. The new notes get the exact times they ended up at.
// Returns false if a roll would be lost because its cell already holds another effect.
inline bool apply (Pattern& p, int speed, std::vector<Change>& changes)
{
    std::vector<bool> stays (changes.size(), false), sameEnd (changes.size(), false);

    for (size_t i = 0; i < changes.size(); ++i)
    {
        auto& c = changes[i];
        if (! c.from) continue;
        stays[i]   = c.to && c.to->lane == c.from->lane && c.to->time == c.from->time;
        sameEnd[i] = stays[i] && c.to->hasEnd == c.from->hasEnd && (! c.to->hasEnd || c.to->end == c.from->end);
        if (! stays[i]) { take (p, speed, *c.from); continue; }
        if (c.from->hasEnd && ! sameEnd[i]) takeEnds (p, speed, *c.from);
        if (auto e = find (p, speed, c.from->lane, c.from->time, true))
        {
            auto& cell = e->extra >= 0 ? p.extras[(size_t) e->extra].cell : p.at (e->row, e->lane);
            cell.note = c.to->cell.note; cell.volume = c.to->cell.volume; cell.instrument = c.to->cell.instrument;
        }
    }

    std::vector<std::pair<int, double>> placed;
    const auto isPlaced = [&placed] (double time, int lane)
    {
        return std::any_of (placed.begin(), placed.end(), [=] (const auto& q) { return q.first == lane && std::abs (q.second - time) < kSame; });
    };
    for (size_t i = 0; i < changes.size(); ++i)
    {
        if (! changes[i].to || stays[i]) continue;
        auto& n = *changes[i].to;
        n.time = juce::jlimit (0.0, p.lastTime(), n.time);

        const auto endOf = [&] (const Event& hit)
        {
            const auto e = nextAfter (p, speed, n.lane, hit.time, false);
            return e && ! e->cell.hasHit() ? e : std::nullopt;
        };
        if (const auto o = find (p, speed, n.lane, n.time, true, 1.0e-4))                  // one note at a time: it takes the other one's place
        {
            Note other;
            other.lane = n.lane; other.time = o->time;
            if (const auto e = endOf (*o)) { other.hasEnd = true; other.end = e->time; }
            take (p, speed, other);
        }
        if (const auto o = hitBefore (p, speed, n.lane, n.time); o && ! isPlaced (o->time, n.lane))
            if (const auto e = endOf (*o); e && n.time < e->time + kGap - 1.0e-6)           // it lands inside a longer note, which now ends there
            {
                p.remove (*e);
                Note other;
                other.lane = n.lane; other.time = o->time; other.cell = o->cell;
                if (n.time - kGap >= minEnd (other, speed)) p.put (n.lane, n.time - kGap, e->cell, speed);
            }
        if (auto e = find (p, speed, n.lane, n.time, false)) p.remove (*e);                 // a leftover off at the very same time

        const double length = n.end - n.time;
        n.time = p.put (n.lane, n.time, n.cell, speed);
        n.end = n.time + length;
        placed.push_back ({ n.lane, n.time });

        const auto e = find (p, speed, n.lane, n.time, true);
        const bool rolls = n.cell.retrigTicks() > 0 || ! n.tail.empty();
        if (! e || (rolls && e->extra >= 0)) { if (rolls) return false; continue; }
        for (int k = 0; k < (int) n.tail.size() && e->row + 1 + k < p.rows && p.at (e->row + 1 + k, n.lane).isEmpty(); ++k)
            p.at (e->row + 1 + k, n.lane) = n.tail[(size_t) k];
    }

    for (size_t i = 0; i < changes.size(); ++i)
        if (changes[i].to && changes[i].to->hasEnd && ! sameEnd[i]) putEnd (p, speed, *changes[i].to);
    return true;
}
} // namespace pt::roll

//==============================================================================
class PianoRollView : public juce::Component, private juce::Timer, private juce::ScrollBar::Listener
{
public:
    explicit PianoRollView (PIGTrackerAudioProcessor& p) : proc (p)
    {
        setWantsKeyboardFocus (true);

        for (auto* b : { &drumsButton, &pitchButton })
        {
            b->setClickingTogglesState (true);
            b->setRadioGroupId (1);
            b->setColour (juce::TextButton::buttonOnColourId, pt::colours::barRow.brighter (0.3f));
        }
        drumsButton.setConnectedEdges (juce::Button::ConnectedOnRight);
        pitchButton.setConnectedEdges (juce::Button::ConnectedOnLeft);
        drumsButton.setTooltip ("One row per lane");
        pitchButton.setTooltip ("A keyboard for the selected lane");
        drumsButton.onClick = [this] { if (drumsButton.getToggleState()) setPitch (false); };
        pitchButton.onClick = [this] { if (pitchButton.getToggleState()) setPitch (true); };

        snapButton.setTooltip ("Notes snap to the rows. Hold Alt while dragging for the opposite.");
        snapButton.onClick = [this] { proc.rollSnap = snapButton.getToggleState(); };

        for (int b : { 1, 2, 4, 8, 16 }) barsBox.addItem ("Show " + juce::String (b) + (b == 1 ? " bar" : " bars"), b);
        barsBox.setTooltip ("How many bars fit on screen");
        barsBox.onChange = [this] { proc.rollBars = juce::jmax (1, barsBox.getSelectedId()); clampScroll(); repaint(); };

        for (auto* c : std::initializer_list<juce::Component*> { &drumsButton, &pitchButton, &snapButton, &barsBox })
        {
            c->setWantsKeyboardFocus (false);          // the keys stay with the notes
            c->setMouseClickGrabsKeyboardFocus (false);
            addAndMakeVisible (c);
        }
        for (auto* s : { &timeBar, &pitchBar })
        {
            s->addListener (this);
            s->setAutoHide (true);
            s->setColour (juce::ScrollBar::thumbColourId, pt::colours::dimText.withAlpha (0.6f));
            addAndMakeVisible (s);
        }
        refresh();
        startTimerHz (30);
    }

    ~PianoRollView() override { cancelDrag(); }

    bool follow = true;                           // keep the playhead on screen
    std::function<void (int)> onLaneClicked;

    // After undo, or when another pattern is shown.
    void refresh()
    {
        cancelDrag();
        selection.clear(); hover.reset();
        drumsButton.setToggleState (! proc.rollPitch, juce::dontSendNotification);
        pitchButton.setToggleState (proc.rollPitch, juce::dontSendNotification);
        snapButton.setToggleState (proc.rollSnap, juce::dontSendNotification);
        barsBox.setSelectedId (proc.rollBars, juce::dontSendNotification);
        shownLane = proc.selectedLane;
        rebuild();
        clampScroll();
        resized();
        repaint();
    }

    // Brings a place into view and selects the notes there.
    void showAt (double row, int lane)
    {
        cancelDrag();
        rebuild();
        lane = juce::jlimit (0, proc.numLanes() - 1, lane);
        pickLane (lane);
        shownLane = proc.selectedLane;
        if (row < leftRow || row > leftRow + visibleRows() - 1) leftRow = row - visibleRows() / 3.0;
        clampScroll();
        selection.clear();
        for (const auto& n : notes) if (n.lane == lane && std::abs (n.time - row) <= 0.5) selection.push_back (keyOf (n));
        markSelected();
        if (proc.rollPitch) showLanePitch();
        repaint();
    }

    double firstRowShown() const { return leftRow; }

    //==========================================================================
    void resized() override
    {
        auto bar = getLocalBounds().removeFromTop (kBar).reduced (4, 3);
        drumsButton.setBounds (bar.removeFromLeft (62));
        pitchButton.setBounds (bar.removeFromLeft (62));
        bar.removeFromLeft (10);
        snapButton.setBounds (bar.removeFromLeft (68));
        barsBox.setBounds (bar.removeFromLeft (112));
        const auto gr = grid();
        timeBar.setBounds (gr.getX(), getHeight() - kScroll, gr.getWidth(), kScroll);
        pitchBar.setBounds (gr.getRight(), gr.getY(), kScroll, gr.getHeight());
        clampScroll();
    }

    void visibilityChanged() override { if (isVisible()) tick(); }

    //==========================================================================
    void paint (juce::Graphics& g) override
    {
        namespace C = pt::colours;
        const auto gr = grid();
        g.fillAll (C::background);

        g.setColour (C::panel);
        g.fillRect (getLocalBounds().removeFromTop (kBar));
        g.setFont (juce::FontOptions (13.0f));
        g.setColour (C::text);
        const int from = barsBox.getRight() + 14;
        g.drawText (readout(), from, 0, juce::jmax (0, getWidth() - from - 8), kBar, juce::Justification::centredLeft, true);

        if (gr.getWidth() < 8 || gr.getHeight() < 8) return;

        paintGrid (g, gr);
        {
            juce::Graphics::ScopedSaveState ss (g);
            g.reduceClipRegion (gr);
            paintNotes (g, gr);
            if (drag.mode == Drag::Box && drag.moved)
            {
                const auto box = boxNow();
                g.setColour (C::text.withAlpha (0.10f)); g.fillRect (box);
                g.setColour (C::text.withAlpha (0.7f));  g.drawRect (box, 1.0f);
            }
        }
        if (proc.rollPitch) paintKeys (g, gr); else paintNames (g, gr);
        paintStrip (g);

        if (const double t = playingHere(); t >= 0)
            if (const float x = xOf (t); x >= gr.getX() && x <= gr.getRight())
            {
                g.setColour (C::accent);
                g.fillRect (x - 0.75f, (float) kBar, 1.5f, (float) (getHeight() - kBar - kScroll));
            }
    }

    //==========================================================================
    void mouseMove (const juce::MouseEvent& e) override
    {
        const auto h = hitTest (e.position);
        setHover (h.index >= 0 ? h.index : strip().contains (e.getPosition()) ? barAt (e.position.x) : -1);
        setMouseCursor (h.index >= 0 && h.edge ? juce::MouseCursor::LeftRightResizeCursor : juce::MouseCursor::NormalCursor);
    }
    void mouseExit (const juce::MouseEvent&) override { setHover (-1); }

    void mouseDown (const juce::MouseEvent& e) override
    {
        cancelDrag();
        tick();
        const auto p = e.position;
        const auto gr = grid();
        if (gr.getWidth() < 8 || gr.getHeight() < 8 || p.y < kBar + kRuler) return;

        drag.down = drag.last = p; drag.mods = e.mods;
        drag.moved = drag.timeMoved = false;
        drag.downTime = timeAt (p.x); drag.downPitch = pitchAt (p.y); drag.downLane = laneAt (p.y);

        if (p.x < gr.getX())
        {
            if (p.y >= gr.getBottom() || e.mods.isPopupMenu()) return;
            if (proc.rollPitch) { drag.mode = Drag::Keys; drag.key = drag.downPitch; hear (proc.selectedLane, drag.key, lastVol, true); }
            else { pickLane (drag.downLane); hear (drag.downLane, pt::kDefaultNote, lastVol, true); }
            return;
        }

        if (strip().toFloat().contains (p))
        {
            const int i = barAt (p.x);
            if (i < 0 || e.mods.isPopupMenu()) return;
            grab (i, false, Drag::Strength);
            return;
        }
        if (! gr.toFloat().contains (p)) return;

        const auto h = hitTest (p);
        if (e.mods.isPopupMenu())
        {
            if (h.index >= 0)
            {
                if (! notes[(size_t) h.index].selected) { selection = { keyOf (notes[(size_t) h.index]) }; markSelected(); }
                deleteSelected();
            }
            else deleteStrayAt (p);
            return;
        }
        if (h.index >= 0)
        {
            const auto& n = notes[(size_t) h.index];
            if (e.mods.isShiftDown() || e.mods.isCommandDown())
            {
                const auto k = keyOf (n);
                if (n.selected) selection.erase (std::remove_if (selection.begin(), selection.end(), [&k] (const Key& o) { return same (o, k); }), selection.end());
                else            selection.push_back (k);
                markSelected(); repaint();
                return;
            }
            grab (h.index, h.edge, h.edge ? Drag::Resize : Drag::Move);
            return;
        }
        if (e.mods.isCommandDown() || e.mods.isShiftDown())
        {
            drag.before = e.mods.isShiftDown() ? selection : std::vector<Key>();
            selection = drag.before;
            drag.mode = Drag::Box;
            markSelected(); repaint();
            return;
        }
        if (drag.downTime < 0 || drag.downTime >= shown.rows) return;

        // A new note
        const int lane = proc.rollPitch ? proc.selectedLane : drag.downLane;
        if (! proc.rollPitch) pickLane (lane);
        startDrag (Drag::Create);
        drag.made = {};
        drag.made.cell.instrument = (uint8_t) (lane + 1);
        drag.made.cell.volume = (int8_t) lastVol;
        placeNew();
        hear (lane, proc.rollPitch ? drag.downPitch : pt::kDefaultNote, lastVol);
    }

    void mouseDrag (const juce::MouseEvent& e) override
    {
        if (drag.mode == Drag::None) return;
        drag.last = e.position; drag.mods = e.mods;
        dragTo();
    }

    void mouseUp (const juce::MouseEvent& e) override
    {
        if (drag.mode == Drag::None) return;
        const auto d = drag.mode;
        drag.last = e.position; drag.mods = e.mods;
        dragTo();
        const bool moved = drag.moved;
        cancelDrag();
        if (moved && selection.size() == 1)
            for (const auto& n : notes)
                if (n.selected)
                {
                    if (d == Drag::Strength) hear (n.lane, n.cell.note, n.cell.vol());
                    if (! proc.rollPitch && (d == Drag::Move || d == Drag::Create)) { pickLane (n.lane); break; }
                }
        repaint();
    }

    void mouseDoubleClick (const juce::MouseEvent& e) override
    {
        const auto gr = grid();
        if (drag.moved || e.mods.isPopupMenu()) return;
        if (e.position.x < gr.getX())
        {
            if (proc.rollPitch || e.position.y < gr.getY() || e.position.y >= gr.getBottom()) return;
            pickLane (laneAt (e.position.y));
            setPitch (true);
            return;
        }
        if (e.mods.isShiftDown() || e.mods.isCommandDown()) return;
        const int i = hitTest (e.position).index;
        if (i < 0 || ! notes[(size_t) i].hasEnd) return;
        pt::roll::Change c { notes[(size_t) i], notes[(size_t) i] };
        c.to->hasEnd = false;
        std::vector<pt::roll::Change> v { c };
        change (shown, v);
    }

    void mouseWheelMove (const juce::MouseEvent& e, const juce::MouseWheelDetails& w) override
    {
        const bool sideways = std::abs (w.deltaX) > std::abs (w.deltaY);
        if (proc.rollPitch && ! sideways && ! e.mods.isShiftDown()) topPitch += w.deltaY * 16.0;
        else leftRow -= (sideways ? w.deltaX : w.deltaY) * visibleRows() * 0.5;
        clampScroll();
        repaint();
        if (drag.mode != Drag::None) dragTo();
    }

    //==========================================================================
    bool keyPressed (const juce::KeyPress& key) override
    {
        const int code = key.getKeyCode();
        const auto m = key.getModifiers();
        const bool plain = ! m.isAnyModifierKeyDown(), alt = m.isAltDown() && ! m.isCommandDown() && ! m.isCtrlDown() && ! m.isShiftDown();
        const bool cmd = m.isCommandDown() && ! m.isAltDown() && ! m.isShiftDown();
        const bool left = code == juce::KeyPress::leftKey, right = code == juce::KeyPress::rightKey;
        const bool up = code == juce::KeyPress::upKey, down = code == juce::KeyPress::downKey;
        const bool del = code == juce::KeyPress::deleteKey || code == juce::KeyPress::backspaceKey;

        const bool ours = (plain && (del || left || right || (proc.rollPitch && (up || down)) || code == 'Q' || code == 'q'))
                       || (alt && (left || right)) || (cmd && (code == 'A' || code == 'a'));
        if (! ours) return false;
        if (drag.mode != Drag::None) return true;      // one thing at a time
        tick();

        if (cmd)
        {
            selection.clear();
            for (const auto& n : notes) if (mine (n)) selection.push_back (keyOf (n));
            markSelected(); repaint();
        }
        else if (del)              deleteSelected();
        else if (left || right)    moveSelected ((left ? -1.0 : 1.0) * (alt ? 0.01 : 1.0), 0);
        else if (up || down)       moveSelected (0, up ? 1 : -1);
        else                       toGrid();
        return true;
    }

    // Called 30 times a second: follows the playhead and notices changes made elsewhere.
    void tick()
    {
        if (proc.editPatternIndex() != shownIndex) { refresh(); return; }
        if (proc.song().speed != shownSpeed || ! (proc.pattern() == shown))
        {
            cancelDrag();
            rebuild(); clampScroll(); repaint();
        }
        if (proc.selectedLane != shownLane)
        {
            shownLane = proc.selectedLane;
            if (proc.rollPitch) { cancelDrag(); selection.clear(); markSelected(); showLanePitch(); }
            repaint();
        }

        // Dragging past the edge scrolls.
        if (drag.mode == Drag::Create || drag.mode == Drag::Move || drag.mode == Drag::Resize || drag.mode == Drag::Box)
            if (const auto gr = grid(); drag.moved)
            {
                const double l = leftRow, t = topPitch;
                if (drag.last.x < gr.getX())     leftRow -= visibleRows() * 0.02;
                if (drag.last.x > gr.getRight()) leftRow += visibleRows() * 0.02;
                if (proc.rollPitch && drag.last.y < gr.getY())      topPitch += 0.5;
                if (proc.rollPitch && drag.last.y > gr.getBottom()) topPitch -= 0.5;
                clampScroll();
                if (l != leftRow || t != topPitch) { dragTo(); repaint(); }
            }

        const double t = playingHere();
        if (t == lastPlay) return;
        // The view turns when the playhead leaves it, or starts outside it. Scrolling away by hand is left alone.
        const auto inView = [this] (double x) { return x >= leftRow && x < leftRow + visibleRows(); };
        if (follow && drag.mode == Drag::None && t >= 0 && ! inView (t) && (lastPlay < 0 || inView (lastPlay)))
        {
            leftRow = std::floor (t / visibleRows()) * visibleRows();
            clampScroll();
            repaint();
        }
        for (double x : { lastPlay, t })
            if (x >= 0) repaint ((int) std::floor (xOf (x)) - 2, kBar, 5, getHeight() - kBar);
        lastPlay = t;
    }

private:
    using Note = pt::roll::Note;
    struct Shown : Note { bool selected = false; explicit Shown (Note n) : Note (std::move (n)) {} };
    struct Key { int lane; double time; };                 // enough to find a note again after a change
    struct Hit { int index = -1; bool edge = false; };

    struct Drag
    {
        enum Mode { None, Create, Move, Resize, Strength, Box, Keys } mode = None;
        pt::Pattern base;                    // the pattern at mouse down. Every step starts from it
        std::vector<Note> items;             // the notes being changed, as they were then
        size_t grabbed = 0;
        Note made;                           // the new one
        std::vector<Key> before;             // what was selected before the box
        juce::Point<float> down, last;
        juce::ModifierKeys mods;
        double downTime = 0, edge = 0;
        int downPitch = 60, downLane = 0, key = -1, heardLane = -1, heardPitch = -1;
        bool moved = false, timeMoved = false, gesture = false;
    };

    static constexpr int kBar = 28, kRuler = 18, kLeft = 96, kScroll = 10, kMargin = 14, kKeyH = 14;

    PIGTrackerAudioProcessor& proc;
    juce::TextButton drumsButton { "Drums" }, pitchButton { "Pitch" };
    juce::ToggleButton snapButton { "Snap" };
    juce::ComboBox barsBox;
    juce::ScrollBar timeBar { false }, pitchBar { true };

    pt::Pattern shown;                       // what is on screen
    int shownIndex = -1, shownSpeed = 0, shownLane = -1;
    std::vector<Shown> notes;
    std::vector<pt::roll::Stray> strays;
    std::vector<Key> selection;
    std::optional<Key> hover;
    Drag drag;
    double leftRow = 0, topPitch = 72, lastPlay = -1;
    int lastVol = 64;

    //==========================================================================
    // Places
    int stripHeight() const { return getHeight() < 200 ? 0 : juce::jlimit (36, 76, getHeight() / 6); }
    juce::Rectangle<int> grid() const
    {
        const int top = kBar + kRuler;
        return { kLeft, top, juce::jmax (0, getWidth() - kLeft - (proc.rollPitch ? kScroll : 0)), juce::jmax (0, getHeight() - top - stripHeight() - kScroll) };
    }
    juce::Rectangle<int> strip() const
    {
        const auto gr = grid();
        return { gr.getX(), gr.getBottom(), gr.getWidth(), stripHeight() };
    }
    double visibleRows() const { return (double) shown.rowsPerBar() * juce::jmax (1, proc.rollBars); }
    double rowWidth() const    { return juce::jmax (1.0, (double) grid().getWidth() - kMargin) / visibleRows(); }   // the margin keeps the very last notes in reach
    float  xOf (double time) const  { return (float) (kLeft + (time - leftRow) * rowWidth()); }
    double timeAt (float x) const   { return leftRow + (x - kLeft) / rowWidth(); }
    float  laneHeight() const       { return (float) grid().getHeight() / (float) juce::jmax (1, proc.numLanes()); }
    int    laneAt (float y) const   { return juce::jlimit (0, juce::jmax (0, proc.numLanes() - 1), (int) std::floor ((y - (float) (kBar + kRuler)) / juce::jmax (0.1f, laneHeight()))); }
    double visiblePitches() const   { return (double) grid().getHeight() / kKeyH; }
    float  yOf (int pitch) const    { return (float) (kBar + kRuler + (topPitch - pitch) * kKeyH); }           // top of its row
    int    pitchAt (float y) const  { return juce::jlimit (0, 119, (int) std::ceil (topPitch - (y - (kBar + kRuler)) / kKeyH)); }

    juce::Rectangle<float> noteRect (const Note& n) const
    {
        const float x = xOf (n.time), w = juce::jmax (3.0f, (float) ((n.hasEnd ? n.end - n.time : 1.0) * rowWidth()));
        if (proc.rollPitch) return { x, yOf (n.cell.note) + 1.0f, w, kKeyH - 2.0f };
        const float lh = laneHeight(), h = juce::jmax (2.0f, juce::jmin (26.0f, lh - 4.0f));
        return { x, (float) (kBar + kRuler) + (n.lane + 0.5f) * lh - 0.5f * h, w, h };
    }

    void clampScroll()
    {
        leftRow  = juce::jlimit (0.0, juce::jmax (0.0, shown.rows - visibleRows()), leftRow);
        topPitch = juce::jlimit (juce::jmin (119.0, visiblePitches() - 1.0), 119.0, topPitch);
        timeBar.setRangeLimits (0.0, juce::jmax (visibleRows(), (double) shown.rows), juce::dontSendNotification);
        timeBar.setCurrentRange (leftRow, visibleRows(), juce::dontSendNotification);
        pitchBar.setRangeLimits (0.0, 120.0, juce::dontSendNotification);
        pitchBar.setCurrentRange (119.0 - topPitch, visiblePitches(), juce::dontSendNotification);
        pitchBar.setVisible (proc.rollPitch);
    }
    void scrollBarMoved (juce::ScrollBar* s, double start) override
    {
        if (s == &timeBar) leftRow = start; else topPitch = 119.0 - start;
        clampScroll(); repaint();
    }

    void showLanePitch()             // the lane's notes in the middle, or the drum's own pitch
    {
        int lo = 200, hi = -1;
        for (const auto& n : notes) if (mine (n)) { lo = juce::jmin (lo, (int) n.cell.note); hi = juce::jmax (hi, (int) n.cell.note); }
        const double middle = hi < 0 ? pt::kDefaultNote : 0.5 * (lo + hi);
        topPitch = std::round (middle + 0.5 * visiblePitches());
        clampScroll();
    }

    void setPitch (bool pitch)
    {
        cancelDrag();
        proc.rollPitch = pitch;
        selection.clear(); hover.reset(); markSelected();
        drumsButton.setToggleState (! pitch, juce::dontSendNotification);
        pitchButton.setToggleState (pitch, juce::dontSendNotification);
        shownLane = proc.selectedLane;
        resized();
        if (pitch) showLanePitch();
        repaint();
    }

    void pickLane (int lane)
    {
        if (onLaneClicked) onLaneClicked (lane);
        proc.selectedLane = lane;
        if (! proc.rollPitch) { shownLane = lane; repaint(); }
    }

    //==========================================================================
    // Notes and the selection
    static bool same (const Key& a, const Key& b) { return a.lane == b.lane && std::abs (a.time - b.time) < pt::roll::kSame; }
    static Key  keyOf (const Note& n) { return { n.lane, n.time }; }
    bool mine (const Note& n) const   { return ! proc.rollPitch || n.lane == proc.selectedLane; }    // can be edited in this layout

    void rebuild()
    {
        shown = proc.pattern(); shownIndex = proc.editPatternIndex(); shownSpeed = proc.song().speed;
        notes.clear(); strays.clear();
        for (auto& n : pt::roll::read (shown, shownSpeed, proc.numLanes(), &strays)) notes.emplace_back (std::move (n));
        markSelected();
    }
    void markSelected()
    {
        std::vector<Key> still;
        for (auto& n : notes)
        {
            n.selected = false;
            for (const auto& k : selection) if (same (k, keyOf (n))) { n.selected = true; still.push_back (k); break; }
        }
        selection = std::move (still);
    }

    // Writes a changed copy of the given pattern. Notes that were changed are selected after it.
    bool change (const pt::Pattern& from, std::vector<pt::roll::Change>& changes)
    {
        auto next = std::make_unique<pt::Pattern> (from);
        if (! pt::roll::apply (*next, shownSpeed, changes)) return false;
        proc.changePattern ([&next] (pt::Pattern& p) { p = *next; });
        selection.clear();
        for (const auto& c : changes) if (c.to) selection.push_back (keyOf (*c.to));
        rebuild();
        repaint();
        return true;
    }

    std::vector<Note> selectedNotes() const
    {
        std::vector<Note> v;
        for (const auto& n : notes) if (n.selected && mine (n)) v.push_back (n);
        return v;
    }
    void deleteSelected()
    {
        std::vector<pt::roll::Change> v;
        for (auto& n : selectedNotes()) v.push_back ({ n, {} });
        if (! v.empty()) change (shown, v);
    }
    void moveSelected (double dt, int pitch)
    {
        std::vector<pt::roll::Change> v;
        for (auto& n : selectedNotes())
        {
            if (n.time + dt < -1.0e-9 || n.time + dt > shown.lastTime() || n.cell.note + pitch < 0 || n.cell.note + pitch > 119) return;   // the whole group or nothing
            v.push_back ({ n, moved (n, dt, n.lane, pitch) });
        }
        if (v.empty()) return;
        change (shown, v);
        if (pitch != 0 && v.size() == 1) hear (v[0].to->lane, v[0].to->cell.note, v[0].to->cell.vol());
    }
    // Each note goes to its nearest row. If two would land on the same row, the nearest one does and the other stays.
    void toGrid()
    {
        auto sel = selectedNotes();
        const auto rowOf = [this] (double t) { return (double) juce::jlimit (0, shown.rows - 1, (int) std::ceil (t - 0.5 - 1.0e-6)); };
        std::stable_sort (sel.begin(), sel.end(), [&] (const Note& a, const Note& b) { return std::abs (a.time - rowOf (a.time)) < std::abs (b.time - rowOf (b.time)); });
        std::vector<Key> taken;
        for (const auto& n : notes) if (! n.selected || ! mine (n)) taken.push_back (keyOf (n));
        std::vector<pt::roll::Change> v;
        for (auto& n : sel)
        {
            const Key k { n.lane, rowOf (n.time) };
            const bool free = std::none_of (taken.begin(), taken.end(), [&k] (const Key& o) { return o.lane == k.lane && std::abs (o.time - k.time) < 1.0e-4; });
            auto to = n;
            if (free)
            {
                if (std::abs (n.time - k.time) > 1.0e-9) to = moved (n, k.time - n.time, n.lane, 0);
                if (n.hasEnd) to.end = juce::jmax (k.time + 1.0, std::ceil (n.end - 0.5 - 1.0e-6));
            }
            taken.push_back (free ? k : keyOf (n));
            v.push_back ({ n, to });
        }
        if (! v.empty()) change (shown, v);
    }

    static Note moved (Note n, double dt, int lane, int pitch)
    {
        n.time += dt; n.end += dt;
        if (n.cell.instrument == n.lane + 1) n.cell.instrument = (uint8_t) (lane + 1);
        n.lane = lane;
        n.cell.note = (int16_t) (n.cell.note + pitch);
        return n;
    }

    void deleteStrayAt (juce::Point<float> p)
    {
        for (const auto& s : strays)
            if (std::abs (xOf (s.time) - p.x) <= 4.0f && s.lane == (proc.rollPitch ? proc.selectedLane : laneAt (p.y)))
            {
                proc.changePattern ([&s, this] (pt::Pattern& pat) { pt::roll::takeEnd (pat, shownSpeed, s.lane, s.time); });
                rebuild(); repaint();
                return;
            }
    }

    // Plays a note while the music is stopped. The keyboard and the lane names always sound.
    void hear (int lane, int pitch, int vol, bool always = false)
    {
        if (always || proc.playTime.load() < 0) proc.previewNote (lane, pitch, vol);
    }

    //==========================================================================
    // What is under the mouse
    Hit hitTest (juce::Point<float> p) const
    {
        if (! grid().toFloat().contains (p)) return {};
        const auto row = [&] (const Note& n) { return proc.rollPitch ? n.cell.note == pitchAt (p.y) : n.lane == laneAt (p.y); };
        for (int i = (int) notes.size(); --i >= 0;)          // the later ones are on top
        {
            const auto& n = notes[(size_t) i];
            if (! mine (n) || ! row (n)) continue;
            const auto r = noteRect (n);
            if (p.x >= r.getX() - 1.0f && p.x < r.getRight()) return { i, p.x > r.getRight() - juce::jmin (7.0f, r.getWidth() * 0.3f) };
        }
        for (int i = (int) notes.size(); --i >= 0;)
            if (const auto& n = notes[(size_t) i]; mine (n) && row (n) && p.x >= noteRect (n).getRight() && p.x < noteRect (n).getRight() + 3.0f) return { i, true };
        return {};
    }

    // The bars of the strength strip. Notes at the same time stand side by side if there's room.
    juce::Rectangle<float> barRect (size_t i) const
    {
        const auto s = strip().toFloat().reduced (0.0f, 4.0f);
        const auto& n = notes[i];
        int before = 0, all = 0;
        for (const auto& o : notes)
            if (mine (o) && std::abs (o.time - n.time) < 0.02) { ++all; if (o.lane < n.lane) ++before; }
        const float w = juce::jlimit (2.0f, 6.0f, (float) rowWidth() * 0.4f);
        const float step = juce::jmin (w + 1.0f, (float) rowWidth() * 0.9f / (float) juce::jmax (1, all));
        const float h = juce::jmax (2.0f, s.getHeight() * (float) n.cell.vol() / 64.0f);
        return { xOf (n.time) + (float) before * step, s.getBottom() - h, w, h };
    }
    int barAt (float x) const
    {
        int best = -1;
        double bestScore = 0;
        for (size_t i = 0; i < notes.size(); ++i)
        {
            const auto& n = notes[i];
            if (! mine (n)) continue;
            const auto r = barRect (i);
            const double d = juce::jmax (0.0f, r.getX() - x, x - r.getRight());
            if (d > 6.0) continue;
            const double score = d + (n.selected ? 0.0 : 0.5) + (n.lane == proc.selectedLane ? 0.0 : 0.2);     // on a tie: a selected note, then the selected lane
            if (best < 0 || score < bestScore) { best = (int) i; bestScore = score; }
        }
        return best;
    }

    void setHover (int index)
    {
        const auto old = readout();
        if (index >= 0) hover = keyOf (notes[(size_t) index]); else hover.reset();
        if (readout() != old) repaint (0, 0, getWidth(), kBar);
    }

    //==========================================================================
    // Dragging
    void startDrag (Drag::Mode mode)
    {
        drag.mode = mode;
        drag.base = shown;
        drag.gesture = true;
        drag.items.clear();
        proc.beginGesture();
    }
    void cancelDrag()                     // also the normal end of one
    {
        if (drag.gesture) proc.endGesture();
        drag.gesture = false;
        drag.mode = Drag::None;
    }

    void grab (int index, bool edge, Drag::Mode mode)
    {
        const auto key = keyOf (notes[(size_t) index]);
        const int lane = key.lane;
        if (! notes[(size_t) index].selected) { selection = { key }; markSelected(); }
        lastVol = notes[(size_t) index].cell.vol();
        const Note n = notes[(size_t) index];
        if (! proc.rollPitch) pickLane (lane);
        startDrag (mode);
        drag.items = edge ? std::vector<Note> { n } : selectedNotes();
        for (size_t i = 0; i < drag.items.size(); ++i) if (same (keyOf (drag.items[i]), key)) drag.grabbed = i;
        drag.edge = (n.hasEnd ? n.end : n.time + 1.0) - drag.downTime;
        drag.heardLane = n.lane; drag.heardPitch = n.cell.note;
        hover = key;
        if (mode == Drag::Move && ! edge) hear (n.lane, n.cell.note, n.cell.vol());
        repaint();
    }

    bool snapping() const { return proc.rollSnap != drag.mods.isAltDown(); }

    void dragTo()
    {
        if (drag.gesture && (proc.editPatternIndex() != shownIndex || ! (proc.pattern() == shown)))      // someone else changed it, or undo
        {
            cancelDrag();
            tick();
            return;
        }
        if (drag.last.getDistanceFrom (drag.down) >= 3.0f) drag.moved = true;
        if (! drag.moved && drag.mode != Drag::Keys) return;

        switch (drag.mode)
        {
            case Drag::Create:   placeNew(); break;
            case Drag::Move:     dragMove(); break;
            case Drag::Resize:   dragEnd(); break;
            case Drag::Strength: dragStrength(); break;
            case Drag::Box:      dragBox(); break;
            case Drag::Keys:
                if (const int k = pitchAt (drag.last.y); k != drag.key) { drag.key = k; hear (proc.selectedLane, k, lastVol, true); repaint(); }
                break;
            case Drag::None: break;
        }
    }

    void placeNew()
    {
        auto n = drag.made;
        n.time = juce::jlimit (0.0, shown.lastTime(), timeAt (drag.last.x));
        if (snapping()) n.time = std::floor (n.time);
        n.lane = proc.rollPitch ? proc.selectedLane : laneAt (drag.last.y);
        n.cell.instrument = (uint8_t) (n.lane + 1);
        n.cell.note = (int16_t) (proc.rollPitch ? pitchAt (drag.last.y) : pt::kDefaultNote);
        std::vector<pt::roll::Change> v { { {}, n } };
        if (change (drag.base, v)) { hover = keyOf (*v[0].to); hearMove (n); }
    }

    void dragMove()
    {
        const auto& g = drag.items[drag.grabbed];
        double lo = 1.0e9, hi = -1.0e9;
        int loLane = 99, hiLane = 0, loPitch = 200, hiPitch = 0;
        for (const auto& n : drag.items)
        {
            lo = juce::jmin (lo, n.time); hi = juce::jmax (hi, n.time);
            loLane = juce::jmin (loLane, n.lane); hiLane = juce::jmax (hiLane, n.lane);
            loPitch = juce::jmin (loPitch, (int) n.cell.note); hiPitch = juce::jmax (hiPitch, (int) n.cell.note);
        }

        // Sideways only counts after 3 pixels, so that moving a note up or down keeps its exact time.
        double dt = timeAt (drag.last.x) - drag.downTime;
        if (std::abs (dt) * rowWidth() >= 3.0) drag.timeMoved = true;
        if (! drag.timeMoved) dt = 0;
        else if (snapping())
        {
            double target = std::round (g.time + dt);
            while (target - g.time + hi > shown.rows - 1 + 1.0e-6 && target > 0) target -= 1.0;
            while (target - g.time + lo < -1.0e-6) target += 1.0;
            dt = target - g.time;
            if (dt + hi > shown.lastTime()) dt = 0;          // no row fits the whole group
        }
        else dt = juce::jlimit (-lo, shown.lastTime() - hi, dt);

        const int dLane  = proc.rollPitch ? 0 : juce::jlimit (-loLane, proc.numLanes() - 1 - hiLane, laneAt (drag.last.y) - drag.downLane);
        const int dPitch = proc.rollPitch ? juce::jlimit (-loPitch, 119 - hiPitch, pitchAt (drag.last.y) - drag.downPitch) : 0;

        std::vector<pt::roll::Change> v;
        for (const auto& n : drag.items) v.push_back ({ n, moved (n, dt, n.lane + dLane, dPitch) });
        if (! change (drag.base, v)) return;                 // a roll can't go there: it waits where it was
        const auto& now = *v[drag.grabbed].to;
        hover = keyOf (now);
        hearMove (now);
    }

    void hearMove (const Note& n)          // each new lane or pitch sounds once on the way
    {
        if (n.lane == drag.heardLane && n.cell.note == drag.heardPitch) return;
        if (drag.heardLane >= 0) hear (n.lane, n.cell.note, n.cell.vol());
        drag.heardLane = n.lane; drag.heardPitch = n.cell.note;
    }

    void dragEnd()
    {
        const auto& n = drag.items[0];
        auto to = n;
        to.end = timeAt (drag.last.x) + drag.edge;
        if (snapping()) to.end = juce::jmax (std::floor (n.time + 1.0e-6) + 1.0, std::round (to.end));
        if (! n.hasEnd) { to.hasEnd = true; to.endCell = {}; to.endCell.note = pt::kNoteOff; }
        std::vector<pt::roll::Change> v { { n, to } };
        const auto keep = selection;
        change (drag.base, v);
        selection = keep; markSelected();
    }

    void dragStrength()
    {
        const int dv = juce::roundToInt ((drag.down.y - drag.last.y) * 64.0f / juce::jmax (1.0f, (float) stripHeight() - 8.0f));
        std::vector<pt::roll::Change> v;
        for (const auto& n : drag.items)
        {
            auto to = n;
            to.cell.volume = (int8_t) juce::jlimit (0, 64, n.cell.vol() + dv);
            v.push_back ({ n, to });
        }
        change (drag.base, v);
        lastVol = v[drag.grabbed].to->cell.vol();
    }

    juce::Rectangle<float> boxNow() const { return { juce::Point<float> (xOf (drag.downTime), drag.down.y), drag.last }; }
    void dragBox()
    {
        selection = drag.before;
        const auto box = boxNow();
        for (const auto& n : notes) if (mine (n) && noteRect (n).intersects (box)) selection.push_back (keyOf (n));
        markSelected(); repaint();
    }

    //==========================================================================
    // Words
    static juce::String noteName (int n)
    {
        static const char* names[] = { "C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-" };
        return juce::String (names[n % 12]) + juce::String (n / 12);
    }
    static juce::String number (double v)          // up to two decimals, without zeros at the end
    {
        auto s = juce::String (v, 2);
        while (s.endsWithChar ('0')) s = s.dropLastCharacters (1);
        return s.endsWithChar ('.') ? s.dropLastCharacters (1) : s;
    }
    juce::String place (double time) const
    {
        const int row = juce::jlimit (0, shown.rows - 1, (int) std::ceil (time - 0.5 - 1.0e-6));
        const double off = (time - row) * 100.0;
        const auto r = "Row " + juce::String (row);
        if (std::abs (off) < 0.02) return r + ", on the grid";
        return r + ", " + (std::abs (off) < 0.95 ? juce::String (juce::jmax (0.1, std::abs (off)), 1) : juce::String (juce::roundToInt (std::abs (off))))
                 + (off < 0 ? " % early" : " % late");
    }
    juce::String readout() const
    {
        const juce::String gap = "     ";
        if (hover)
            for (const auto& n : notes)
                if (same (keyOf (n), *hover))
                {
                    const int d = n.cell.note - pt::kDefaultNote;
                    return proc.lane (n.lane).name + gap + place (n.time)
                         + gap + "Strength " + juce::String (juce::roundToInt (n.cell.vol() / 0.64)) + " %"
                         + gap + "Pitch " + noteName (n.cell.note) + (d == 0 ? "" : " (" + juce::String (d > 0 ? "+" : "") + juce::String (d) + ")")
                         + gap + (n.hasEnd ? number (n.end - n.time) + (number (n.end - n.time) == "1" ? " row long" : " rows long") : juce::String ("Rings out"));
                }
        if (selection.size() > 1) return juce::String ((int) selection.size()) + " notes selected";
        return {};
    }

    double playingHere() const
    {
        return proc.playPattern.load() == proc.editPatternIndex() ? proc.playTime.load() : -1.0;
    }

    //==========================================================================
    // Drawing
    static bool blackKey (int pitch) { const int k = pitch % 12; return k == 1 || k == 3 || k == 6 || k == 8 || k == 10; }

    void paintGrid (juce::Graphics& g, juce::Rectangle<int> gr) const
    {
        namespace C = pt::colours;
        const auto st = strip();
        const float rw = (float) rowWidth(), top = (float) gr.getY(), bottom = (float) gr.getBottom(), right = (float) gr.getRight();
        const int first = juce::jmax (0, (int) std::floor (leftRow)), last = juce::jmin (shown.rows - 1, (int) std::ceil (timeAt (right)));
        const int rpb = shown.rowsPerBeat, bar = shown.rowsPerBar();

        g.setColour (C::outside);
        g.fillRect (gr); g.fillRect (st);
        g.fillRect (gr.getX(), kBar, gr.getWidth(), kRuler);

        juce::Graphics::ScopedSaveState ss (g);
        g.reduceClipRegion (gr.getX(), kBar, gr.getWidth(), getHeight() - kBar);
        const float end = juce::jmin (right, xOf (shown.rows));

        // The rows of the pattern. Beats are told apart by a slightly lighter stripe.
        g.setColour (C::otherRow);
        g.fillRect (juce::Rectangle<float>::leftTopRightBottom ((float) gr.getX(), top, end, (float) st.getBottom()));
        for (int r = first - first % rpb; r <= last; r += rpb)
            if ((r % bar / rpb) % 2 == 0)
            {
                g.setColour (C::beatRow.withAlpha (0.42f));
                g.fillRect (juce::Rectangle<float>::leftTopRightBottom (xOf (r), top, juce::jmin (end, xOf (r + rpb)), (float) st.getBottom()));
            }

        // Lanes or keys
        if (proc.rollPitch)
        {
            for (int p = pitchAt (top); p >= 0 && yOf (p) < bottom; --p)
            {
                if (blackKey (p)) { g.setColour (juce::Colours::black.withAlpha (0.45f)); g.fillRect (gr.getX() * 1.0f, yOf (p), end - gr.getX(), (float) kKeyH); }
                if (p == pt::kDefaultNote) { g.setColour (C::accent.withAlpha (0.13f)); g.fillRect (gr.getX() * 1.0f, yOf (p), end - gr.getX(), (float) kKeyH); }
                g.setColour (p % 12 == 0 ? C::beatRow.brighter (0.4f) : C::gridLine);
                g.fillRect ((float) gr.getX(), yOf (p) + kKeyH - 1.0f, end - gr.getX(), 1.0f);
            }
            g.setColour (C::background);
        }
        else
        {
            const float lh = laneHeight();
            g.setColour (juce::Colours::white.withAlpha (0.05f));
            g.fillRect ((float) gr.getX(), top + proc.selectedLane * lh, end - gr.getX(), lh);
            g.setColour (C::beatRow);
            for (int l = 1; l < proc.numLanes(); ++l) g.fillRect ((float) gr.getX(), std::round (top + l * lh), end - gr.getX(), 1.0f);
        }

        // Lines for rows, beats and bars, and the row numbers
        g.setFont (juce::FontOptions (juce::Font::getDefaultMonospacedFontName(), 11.0f, juce::Font::plain));
        const int every = rw >= 24.0f ? 1 : rw * rpb >= 24.0f ? rpb : bar;
        int skip = every;
        while (skip * rw < 24.0f) skip += every;                 // very short bars
        for (int r = first; r <= juce::jmin (shown.rows, last + 1); ++r)
        {
            const bool isBar = r % bar == 0, isBeat = r % rpb == 0;
            const float x = std::round (xOf (r));
            if (! isBar && ! (isBeat && rw * rpb >= 5.0f) && rw < 6.0f) continue;
            if (isBar && rw * bar < 4.0f) continue;
            g.setColour (isBar ? C::barRow.brighter (0.55f) : isBeat ? C::beatRow.brighter (rw < 6.0f ? 0.1f : 0.45f) : juce::Colour (0xff2b2623));
            g.fillRect (x, isBar || isBeat ? (float) kBar : top, 1.0f, (float) (st.getBottom()) - (isBar || isBeat ? (float) kBar : top));
            if (r < shown.rows && r % skip == 0)
            {
                g.setColour (isBar ? C::accent : isBeat ? C::text : C::dimText);
                g.drawText (juce::String (r).paddedLeft ('0', 2), juce::Rectangle<float> (x + 3.0f, (float) kBar, 40.0f, (float) kRuler), juce::Justification::centredLeft, false);
            }
        }
        g.setColour (C::barRow);
        g.fillRect (gr.getX(), gr.getY() - 1, gr.getWidth(), 1);
        if (! st.isEmpty()) g.fillRect (st.getX(), st.getY(), st.getWidth(), 1);
    }

    void paintNotes (juce::Graphics& g, juce::Rectangle<int> gr) const
    {
        // Cuts and offs that end no note
        for (const auto& s : strays)
        {
            const float x = xOf (s.time);
            if (x < gr.getX() - 8 || x > gr.getRight()) continue;
            if (proc.rollPitch && s.lane != proc.selectedLane) continue;
            const float lh = laneHeight(), y = proc.rollPitch ? (float) gr.getY() : gr.getY() + s.lane * lh, h = proc.rollPitch ? (float) gr.getHeight() : lh;
            g.setColour (proc.lane (s.lane).colour.withAlpha (0.7f));
            g.fillRect (x, y + 2.0f, 1.0f, h - 4.0f);
            g.fillRect (x, y + h * 0.5f - 3.0f, 6.0f, 2.0f);
            g.fillRect (x, y + h * 0.5f + 1.0f, 6.0f, 2.0f);
        }

        if (proc.rollPitch)
            for (const auto& n : notes)
                if (! mine (n)) drawNote (g, n, true);
        for (const auto& n : notes) if (mine (n) && ! n.selected) drawNote (g, n, false);
        for (const auto& n : notes) if (mine (n) && n.selected) drawNote (g, n, false);
    }

    void drawNote (juce::Graphics& g, const Shown& n, bool faint) const
    {
        const auto r = noteRect (n);
        const auto clip = g.getClipBounds().toFloat();
        const float past = n.repeats.empty() ? 0.0f : (float) (n.repeats.back() * rowWidth());
        if (r.getX() > clip.getRight() || juce::jmax (r.getRight(), r.getX() + past) + 2.0f < clip.getX()) return;

        const auto lane = proc.lane (n.lane).colour;
        // A softer hit is a little darker.
        const auto col = faint ? lane.withAlpha (0.22f) : lane.withMultipliedBrightness (0.6f + 0.4f * (float) n.cell.vol() / 64.0f);
        const auto dark = juce::Colours::black.withAlpha (faint ? 0.35f : 0.75f);
        const float w = r.getWidth(), h = r.getHeight();

        juce::Path shape;
        if (n.hasEnd) shape.addRectangle (r);
        else
        {
            const float round = juce::jmin (h * 0.5f, w * 0.6f);
            shape.addRoundedRectangle (r.getX(), r.getY(), w, h, round, round, false, true, false, true);
        }
        g.setColour (col);
        g.fillPath (shape);

        // A roll: a thin mark wherever it hits again
        for (double t : n.repeats)
        {
            if (n.hasEnd && n.time + t > n.end + 1.0e-6) break;
            const float x = r.getX() + (float) (t * rowWidth());
            if (x > clip.getRight()) break;
            const bool inside = x < r.getRight() - 1.0f;
            g.setColour (inside ? dark : col);
            g.fillRect (x, r.getY() + (inside ? 0.0f : h * 0.2f), inside ? 1.0f : 2.0f, inside ? h : h * 0.6f);
        }

        if (n.hasEnd)
        {
            g.setColour (dark);
            const float line = juce::jlimit (1.0f, 2.0f, w * 0.12f);
            g.fillRect (r.getRight() - line - juce::jmin (3.0f, w * 0.2f), r.getY() + 1.0f, line, h - 2.0f);
        }

        const int d = n.cell.note - pt::kDefaultNote;
        const bool number = ! proc.rollPitch && d != 0;
        const auto words = juce::String (d > 0 ? "+" : "") + juce::String (d);
        const bool numberInside = number && w >= 17.0f && h >= 10.0f, both = numberInside && h >= 20.0f;     // a low block has room for the number or the dots
        if (! n.hasEnd && w >= 17.0f && h >= 7.0f && n.repeats.empty() && (both || ! numberInside))
        {
            const float dot = juce::jlimit (2.0f, 3.5f, w * 0.11f), step = dot * 1.9f;
            const float cx = r.getX() + w * 0.46f, cy = numberInside ? r.getBottom() - dot - 2.5f : r.getCentreY();
            g.setColour (dark);
            for (int i = -1; i <= 1; ++i) g.fillEllipse (cx + i * step - dot * 0.5f, cy - dot * 0.5f, dot, dot);
        }
        if (number)
        {
            g.setFont (juce::FontOptions (11.0f, juce::Font::bold));
            if (numberInside)
            {
                g.setColour (juce::Colours::black.withAlpha (0.85f));
                g.drawText (words, juce::Rectangle<float> (r.getX() + (w < 22.0f ? 1.5f : 3.0f), r.getY(), w, n.hasEnd || ! n.repeats.empty() || ! both ? h : h * 0.62f), juce::Justification::centredLeft, false);
            }
            else if (laneHeight() - h >= 16.0f && rowWidth() >= 5.0)          // no room inside: just above it
            {
                g.setColour (lane);
                g.setFont (juce::FontOptions (10.0f));
                g.drawText (words, juce::Rectangle<float> (r.getX() - 1.0f, r.getY() - 10.0f, 30.0f, 10.0f), juce::Justification::centredLeft, false);
            }
        }

        if (faint || (w < 6.0f && ! n.selected)) return;
        g.setColour (n.selected ? juce::Colours::white : juce::Colours::black.withAlpha (0.8f));       // the outline keeps neighbours apart
        g.strokePath (shape, juce::PathStrokeType (n.selected ? 1.6f : 0.8f));
    }

    void paintNames (juce::Graphics& g, juce::Rectangle<int> gr) const
    {
        namespace C = pt::colours;
        const float lh = laneHeight();
        for (int l = 0; l < proc.numLanes(); ++l)
        {
            const juce::Rectangle<float> r (0.0f, gr.getY() + l * lh, (float) kLeft - 1.0f, lh);
            const bool on = l == proc.selectedLane;
            g.setColour (on ? C::barRow : C::panel);
            g.fillRect (r.reduced (0.0f, 0.5f));
            g.setColour (proc.lane (l).colour);
            g.fillRect (r.reduced (0.0f, 0.5f).withWidth (5.0f));
            if (lh < 8.0f) continue;
            g.setColour (on ? juce::Colours::white : C::text);
            g.setFont (juce::FontOptions (juce::jlimit (8.0f, 13.0f, lh * 0.8f)));
            g.drawText (proc.lane (l).name, r.withTrimmedLeft (11.0f).withTrimmedRight (3.0f), juce::Justification::centredLeft, true);
        }
    }

    void paintKeys (juce::Graphics& g, juce::Rectangle<int> gr) const
    {
        namespace C = pt::colours;
        g.setColour (C::panel);
        g.fillRect (0, kBar, kLeft - 1, kRuler);
        g.setColour (proc.lane (proc.selectedLane).colour);
        g.setFont (juce::FontOptions (12.0f, juce::Font::bold));
        g.drawText (proc.lane (proc.selectedLane).name, 6, kBar, kLeft - 10, kRuler, juce::Justification::centredLeft, true);

        juce::Graphics::ScopedSaveState ss (g);
        g.reduceClipRegion (0, gr.getY(), kLeft, gr.getHeight());
        g.setFont (juce::FontOptions (juce::Font::getDefaultMonospacedFontName(), 11.0f, juce::Font::plain));
        for (int p = pitchAt ((float) gr.getY()); p >= 0 && yOf (p) < gr.getBottom(); --p)
        {
            const juce::Rectangle<float> r (0.0f, yOf (p), (float) kLeft - 1.0f, kKeyH - 1.0f);
            const bool down = drag.mode == Drag::Keys && drag.key == p, own = p == pt::kDefaultNote;
            g.setColour (juce::Colour (0xffb9b0a4));
            g.fillRect (r);
            if (blackKey (p)) { g.setColour (juce::Colour (0xff1c1917)); g.fillRect (r.withTrimmedRight (kLeft * 0.38f).expanded (0.0f, 0.5f)); }
            if (own || down) { g.setColour (C::accent.withAlpha (down ? 1.0f : 0.75f)); g.fillRect (blackKey (p) ? r.withTrimmedRight (kLeft * 0.38f) : r); }
            if (p % 12 == 0) { g.setColour (juce::Colours::black); g.drawText (noteName (p), r.withTrimmedRight (5.0f), juce::Justification::centredRight, false); }
        }
    }

    void paintStrip (juce::Graphics& g) const
    {
        namespace C = pt::colours;
        const auto s = strip();
        if (s.isEmpty()) return;
        const juce::Rectangle<int> label (0, s.getY(), kLeft - 1, s.getHeight());
        g.setColour (C::panel); g.fillRect (label);
        g.setColour (C::barRow); g.fillRect (label.withHeight (1));
        g.setColour (C::text);   g.setFont (juce::FontOptions (13.0f));
        g.drawText ("Strength", label.withTrimmedLeft (11), juce::Justification::centredLeft, true);
        g.setColour (C::dimText); g.setFont (juce::FontOptions (10.0f));
        g.drawText ("100 %", label.reduced (4, 3), juce::Justification::topRight, false);
        g.drawText ("0", label.reduced (4, 2), juce::Justification::bottomRight, false);

        juce::Graphics::ScopedSaveState ss (g);
        g.reduceClipRegion (s);
        g.setColour (C::beatRow);
        g.fillRect (s.getX(), s.getCentreY(), s.getWidth(), 1);

        // Tall ones first, so that no bar is hidden where they overlap.
        const auto clip = g.getClipBounds().toFloat();
        std::vector<size_t> order;
        for (size_t i = 0; i < notes.size(); ++i)
            if (const float x = xOf (notes[i].time); mine (notes[i]) && x > clip.getX() - 60 && x < clip.getRight() + 2) order.push_back (i);
        std::stable_sort (order.begin(), order.end(), [this] (size_t a, size_t b) { return notes[a].cell.vol() > notes[b].cell.vol(); });
        for (size_t i : order)
        {
            const auto& n = notes[i];
            const auto r = barRect (i);
            g.setColour (n.selected ? juce::Colours::white : proc.lane (n.lane).colour);
            g.fillRect (r);
            if (n.selected) { g.setColour (proc.lane (n.lane).colour); g.fillRect (r.reduced (1.0f)); }
        }
    }

    void timerCallback() override { if (isVisible()) tick(); }

    JUCE_DECLARE_NON_COPYABLE_WITH_LEAK_DETECTOR (PianoRollView)
};
