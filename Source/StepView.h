#pragma once

// The step sequencer grid: lanes as rows, one column per tracker row.
// One page shows one bar. Click = toggle a hit, drag up/down = volume,
// right-click = note delay / retrigger menu. Notes off the grid sit slightly left
// or right of their cell, and a cell with more than one note shows how many.

#include <JuceHeader.h>
#include "PluginProcessor.h"
#include "Colours.h"

class StepView : public juce::Component, private juce::Timer
{
public:
    static constexpr int kHeader = 18;

    explicit StepView (PIGTrackerAudioProcessor& p) : proc (p) { startTimerHz (30); }

    std::function<void()> onPageChanged;
    std::function<void (int)> onLaneClicked;
    std::function<void (int, int)> onManyNotes;   // double click on a cell with more than one note: row, lane
    bool follow = true;

    int rowsPerPage() const { return proc.pattern().rowsPerBar() * juce::jmax (1, proc.barsVisible); }
    int numPages() const    { return juce::jmax (1, (proc.pattern().rows + rowsPerPage() - 1) / rowsPerPage()); }
    int getPage() const     { return page; }

    void setPage (int newPage)
    {
        newPage = juce::jlimit (0, numPages() - 1, newPage);
        if (newPage != page) { page = newPage; repaint(); if (onPageChanged) onPageChanged(); }
    }

    float laneHeight() const { return (float) (getHeight() - kHeader) / (float) juce::jmax (1, proc.numLanes()); }

    //==========================================================================
    void paint (juce::Graphics& g) override
    {
        namespace C = pt::colours;
        const auto& pat = proc.pattern();
        const int speed = proc.song().speed;
        const int cols = rowsPerPage();
        const int first = page * cols;
        const float colW = (float) getWidth() / (float) cols;
        const float lh = laneHeight();

        g.fillAll (C::gridLine);

        // Header: row numbers, shaded like the grid.
        g.setFont (juce::FontOptions (juce::Font::getDefaultMonospacedFontName(), 11.0f, juce::Font::plain));
        for (int c = 0; c < cols; ++c)
        {
            const int row = first + c;
            juce::Rectangle<float> r (c * colW, 0.0f, colW, (float) kHeader);
            if (row >= pat.rows) { g.setColour (C::outside); g.fillRect (r.reduced (0.5f)); continue; }
            g.setColour (C::rowShade (row, pat.rowsPerBeat, pat.rowsPerBar()).brighter (0.1f));
            g.fillRect (r.reduced (0.5f));
            // Label every row if there's room, else beats, else just bars.
            const bool bar  = row % pat.rowsPerBar() == 0;
            const bool beat = row % pat.rowsPerBeat == 0;
            const bool show = colW >= 22.0f || (beat && colW * pat.rowsPerBeat >= 22.0f) || bar;
            if (show)
            {
                g.setColour (beat ? C::text : C::dimText);
                g.drawText (juce::String (row).paddedLeft ('0', 2), r, juce::Justification::centred, false);
            }
        }

        // Cells: first the grid, then the hits, which can reach into the cell before
        for (int l = 0; l < proc.numLanes(); ++l)
            for (int c = 0; c < cols; ++c)
            {
                const int row = first + c;
                g.setColour (row >= pat.rows ? C::outside : C::rowShade (row, pat.rowsPerBeat, pat.rowsPerBar()));
                g.fillRect (cellRect (l, c, colW, lh));
            }
        for (int l = 0; l < proc.numLanes(); ++l)
        {
            const auto laneCol = proc.lane (l).colour;
            for (int c = 0; c < cols && first + c < pat.rows; ++c)
            {
                const int row = first + c;
                auto cell = cellRect (l, c, colW, lh);
                const auto& cl = pat.at (row, l);
                if (cl.hasHit() || pat.isRetrigContinuation (row, l)) drawHit (g, pat, row, l, cell, laneCol, speed);
                else if (cl.isCutOrOff()) drawCutOff (g, cl, cell, laneCol, speed);
                if (pat.notesAt (row, l) > 1) drawCount (g, pat.notesAt (row, l), cell);

                if (dragging && row == dragRow && l == dragLane)
                {
                    g.setColour (juce::Colours::white);
                    g.drawText (juce::String (cl.vol()), cell.reduced (2.0f), juce::Justification::topLeft, false);
                }
            }
        }

        // Playhead
        const int pr = playingRowHere();
        if (pr >= first && pr < first + cols)
        {
            juce::Rectangle<float> r ((pr - first) * colW, 0.0f, colW, (float) getHeight());
            g.setColour (juce::Colours::white.withAlpha (0.10f));
            g.fillRect (r);
            g.setColour (C::accent.withAlpha (0.8f));
            g.drawRect (r, 1.5f);
        }
    }

    //==========================================================================
    void mouseDown (const juce::MouseEvent& e) override
    {
        int row, l;
        if (! cellAt (e.position, row, l)) return;
        if (onLaneClicked) onLaneClicked (l);

        if (e.mods.isPopupMenu()) { showCellMenu (row, l); return; }

        const auto& cl = proc.pattern().at (row, l);
        if (e.getNumberOfClicks() > 1 && proc.pattern().notesAt (row, l) > 1 && onManyNotes) { onManyNotes (row, l); return; }
        proc.beginGesture();          // one drag is one step to undo
        dragRow = row; dragLane = l; dragStartY = e.position.y;
        dragged = false;
        if (cl.hasHit())
        {
            removeOnClick = true;
            dragStartVol = cl.vol();
        }
        else
        {
            removeOnClick = false;
            dragStartVol = 64;
            proc.editCell (row, l, [l] (pt::Cell& c)
            {
                c.clear();
                c.note = pt::kDefaultNote; c.instrument = (uint8_t) (l + 1); c.volume = 64;
            });
        }
        dragging = true;
        repaint();
    }

    void mouseDrag (const juce::MouseEvent& e) override
    {
        if (! dragging) return;
        const float dy = dragStartY - e.position.y;
        if (std::abs (dy) > 3.0f) dragged = true;
        if (! dragged) return;
        const int v = juce::jlimit (0, 64, dragStartVol + (int) std::lround (dy * 0.5f));
        proc.editCell (dragRow, dragLane, [v] (pt::Cell& c) { c.volume = (int8_t) v; });
        repaint();
    }

    void mouseUp (const juce::MouseEvent&) override
    {
        if (dragging && removeOnClick && ! dragged)
            proc.editCell (dragRow, dragLane, [] (pt::Cell& c) { c.clear(); });
        if (dragging) proc.endGesture();
        dragging = false;
        repaint();
    }

    void mouseWheelMove (const juce::MouseEvent&, const juce::MouseWheelDetails& w) override
    {
        if (std::abs (w.deltaY) > 0.0f) setPage (page + (w.deltaY < 0 ? 1 : -1));
    }

private:
    PIGTrackerAudioProcessor& proc;
    int page = 0;
    int lastPlayRow = -2;

    bool dragging = false, dragged = false, removeOnClick = false;
    int dragRow = 0, dragLane = 0, dragStartVol = 64;
    float dragStartY = 0.0f;

    juce::Rectangle<float> cellRect (int lane, int col, float colW, float lh) const
    {
        return juce::Rectangle<float> (col * colW, kHeader + lane * lh, colW, lh).reduced (0.5f);
    }

    bool cellAt (juce::Point<float> p, int& row, int& lane) const
    {
        if (p.y < kHeader) return false;
        const int cols = rowsPerPage();
        const int c = (int) (p.x / ((float) getWidth() / (float) cols));
        lane = (int) ((p.y - kHeader) / laneHeight());
        row = page * cols + c;
        return c >= 0 && c < cols && lane >= 0 && lane < proc.numLanes() && row < proc.pattern().rows;
    }

    // Draws what the engine will actually play in this cell: one block per
    // trigger (note, retriggers, continued retriggers), as tall as its volume.
    static void drawHit (juce::Graphics& g, const pt::Pattern& pat, int row, int lane,
                         juce::Rectangle<float> cell, juce::Colour col, int speed)
    {
        const auto& cl = pat.at (row, lane);
        const auto inner = cell.reduced (juce::jmin (2.0f, cell.getWidth() * 0.08f), 2.0f);
        auto heightFor = [&] (int vol) { return juce::jmax (3.0f, inner.getHeight() * (float) vol / 64.0f); };

        // Faint outline of the whole cell so delayed hits still read as "this row".
        g.setColour (col.withAlpha (cl.hasHit() ? 0.25f : 0.12f));
        g.drawRect (inner, 1.0f);

        // Collect what sounds in this row, in order of time.
        struct Hit { float at; int vol; bool other; };       // other: shares the cell with the main note
        std::array<Hit, 64> hits; int n = 0;
        pt::eventsOfRow (pat, row, lane, speed, -1.0e9, 1.0e9, [&] (double time, const pt::TickEvent& ev, int, int extra)
        {
            if (ev.kind == pt::TickEvent::Note && n < (int) hits.size()) hits[(size_t) n++] = { (float) (time - row), ev.vol, extra > 0 };
        });
        std::sort (hits.begin(), hits.begin() + n, [] (const Hit& a, const Hit& b) { return a.at < b.at; });
        for (int i = 0, roll = 0; i < n; ++i)
        {
            const float x0 = inner.getX() + hits[(size_t) i].at * inner.getWidth();
            const float x1 = juce::jmax (x0 + 1.0f, inner.getX() + (i + 1 < n ? hits[(size_t) i + 1].at : juce::jmax (1.0f, hits[(size_t) i].at + 0.1f)) * inner.getWidth());
            const float h = heightFor (hits[(size_t) i].vol);
            if (hits[(size_t) i].other) g.setColour (col.darker (0.45f));
            else                                                     // a roll is striped
            {
                g.setColour (roll % 2 == 1 ? col.darker (0.8f) : cl.hasHit() ? col : col.withAlpha (0.75f));
                ++roll;
            }
            g.fillRect (juce::Rectangle<float> (x0, inner.getBottom() - h, x1 - x0, h));
        }

        const float start = cl.hasHit() ? (float) cl.offset (speed) : 0.0f;
        if (start != 0.0f && start < 1.0f)
        {
            // Off the grid: a small white triangle at the point the note starts.
            const float x = inner.getX() + start * inner.getWidth();
            const float w = juce::jlimit (2.0f, 4.0f, cell.getWidth() * 0.25f);
            juce::Path tri;
            tri.addTriangle (x - w, inner.getY(), x + w, inner.getY(), x, inner.getY() + 1.5f * w);
            g.setColour (juce::Colours::white);
            g.fillPath (tri);
            g.fillRect (x - 0.5f, inner.getY(), 1.0f, inner.getHeight());
        }
    }

    // More than one note in this cell: how many, in the top right corner.
    static void drawCount (juce::Graphics& g, int n, juce::Rectangle<float> cell)
    {
        const float w = juce::jmin (13.0f, cell.getWidth());
        const auto r = juce::Rectangle<float> (cell.getRight() - w, cell.getY(), w, 13.0f);
        g.setColour (juce::Colours::white);
        g.fillRect (r);
        g.setColour (juce::Colours::black);
        g.setFont (juce::FontOptions (11.0f, juce::Font::bold));
        g.drawText (juce::String (n), r, juce::Justification::centred, false);
    }

    // Note cut (^^^) / note off (===): a short bar where the sound stops.
    static void drawCutOff (juce::Graphics& g, const pt::Cell& cl, juce::Rectangle<float> cell, juce::Colour col, int speed)
    {
        const auto inner = cell.reduced (juce::jmin (2.0f, cell.getWidth() * 0.08f), 2.0f);
        const float x = inner.getX() + inner.getWidth() * (float) juce::jmin (cl.offset (speed), 0.95);
        g.setColour (col.withAlpha (0.8f));
        const float y = inner.getCentreY();
        g.fillRect (juce::Rectangle<float> (x, y - 1.0f, inner.getRight() - x, 2.0f));
        if (cl.note == pt::kNoteOff)
            g.fillRect (juce::Rectangle<float> (x, y + 3.0f, inner.getRight() - x, 2.0f));
    }

    void showCellMenu (int row, int l)
    {
        const int speed = proc.song().speed;
        const auto cl = proc.pattern().at (row, l);

        juce::PopupMenu delay, retrig, menu;
        for (int d = 0; d < speed; ++d)
            delay.addItem (100 + d, d == 0 ? juce::String ("On the row") : juce::String (d) + " of " + juce::String (speed) + " ticks late",
                           true, cl.hasHit() && cl.retrigTicks() == 0 && cl.delayTicks() == d && cl.nudge == 0.0f);
        retrig.addItem (200, "Off", true, cl.retrigTicks() == 0);
        for (int y = 1; y < speed; ++y)
            retrig.addItem (200 + y, "Every " + juce::String (y) + (y == 1 ? " tick" : " ticks"), true,
                            cl.retrigTicks() == y && cl.retrigVolMode() == 0);
        retrig.addSeparator();
        for (int y = 1; y < speed; ++y)
            retrig.addItem (300 + y, "Every " + juce::String (y) + (y == 1 ? " tick" : " ticks") + ", fading", true,
                            cl.retrigTicks() == y && cl.retrigVolMode() == 0x3);

        menu.addSectionHeader ("Row " + juce::String (row) + ", " + proc.lane (l).name);
        menu.addSubMenu ("Note delay (SDx)", delay);
        menu.addSubMenu ("Retrigger (Qxy)", retrig);
        menu.addSeparator();
        menu.addItem (1, "Clear", cl.hasHit());

        juce::Component::SafePointer<StepView> safe (this);
        menu.showMenuAsync (juce::PopupMenu::Options().withTargetComponent (this).withMousePosition(),
                            [safe, row, l] (int id)
        {
            if (safe == nullptr || id == 0) return;
            auto& p = safe->proc;
            p.editCell (row, l, [id, l] (pt::Cell& c)
            {
                if (id == 1) { c.clear(); return; }
                if (! c.hasHit()) { c.note = pt::kDefaultNote; c.instrument = (uint8_t) (l + 1); c.volume = 64; }
                if (id >= 100 && id < 200) { c.effect = 0; c.param = 0; c.nudge = 0; c.setDelay (id - 100); }
                else if (id >= 200 && id < 300) { c.effect = 0; c.param = 0; c.setRetrig (id - 200, 0); }
                else if (id >= 300) { c.effect = 0; c.param = 0; c.setRetrig (id - 300, 0x3); }
            });
            safe->repaint();
        });
    }

    int playingRowHere() const
    {
        return proc.playPattern.load() == proc.editPatternIndex() ? proc.playRow.load() : -1;
    }

    void timerCallback() override
    {
        const int pr = playingRowHere();
        if (follow && pr >= 0 && ! dragging)
            setPage (pr / rowsPerPage());
        if (pr != lastPlayRow) { lastPlayRow = pr; repaint(); }
    }
};
