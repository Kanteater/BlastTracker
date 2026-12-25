#pragma once

// The step sequencer grid: lanes as rows, one column per tracker row.
// One page shows one bar. Click = toggle a hit, drag up/down = volume,
// right-click = note delay / retrigger menu.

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

        // Cells
        for (int l = 0; l < proc.numLanes(); ++l)
        {
            const auto laneCol = proc.lane (l).colour;
            for (int c = 0; c < cols; ++c)
            {
                const int row = first + c;
                auto cell = cellRect (l, c, colW, lh);
                if (row >= pat.rows) { g.setColour (C::outside); g.fillRect (cell); continue; }

                g.setColour (C::rowShade (row, pat.rowsPerBeat, pat.rowsPerBar()));
                g.fillRect (cell);

                const auto& cl = pat.at (row, l);
                if (cl.hasHit() || pat.isRetrigContinuation (row, l)) drawHit (g, pat, row, l, cell, laneCol, speed);
                else if (cl.isCutOrOff()) drawCutOff (g, cl, cell, laneCol, speed);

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
        const float tickW = inner.getWidth() / (float) speed;
        auto heightFor = [&] (int vol) { return juce::jmax (3.0f, inner.getHeight() * (float) vol / 64.0f); };

        // Faint outline of the whole cell so delayed hits still read as "this row".
        g.setColour (col.withAlpha (cl.hasHit() ? 0.25f : 0.12f));
        g.drawRect (inner, 1.0f);

        // Collect the ticks that sound in this row.
        int ticks[32], vols[32], n = 0;
        for (int t = 0; t < speed && n < 32; ++t)
        {
            const auto ev = pt::eventAt (pat, row, lane, t, speed);
            if (ev.kind == pt::TickEvent::Note) { ticks[n] = t; vols[n] = ev.vol; ++n; }
        }
        const bool striped = n > 1 || ! cl.hasHit();
        for (int i = 0; i < n; ++i)
        {
            const float x0 = inner.getX() + ticks[i] * tickW;
            const float x1 = inner.getX() + (i + 1 < n ? ticks[i + 1] : speed) * tickW;
            const float h = heightFor (vols[i]);
            g.setColour (striped && i % 2 == 1 ? col.darker (0.8f) : col);
            if (! cl.hasHit()) g.setColour (i % 2 == 0 ? col.withAlpha (0.75f) : col.darker (0.8f));
            g.fillRect (juce::Rectangle<float> (x0, inner.getBottom() - h, x1 - x0, h));
        }

        const int start = cl.hasHit() ? juce::jmin (cl.delayTicks(), speed) : 0;
        if (start > 0)
        {
            // Note delay marker: a small white triangle at the point the note starts.
            const float x = inner.getX() + start * tickW;
            const float w = juce::jlimit (2.0f, 4.0f, cell.getWidth() * 0.25f);
            juce::Path tri;
            tri.addTriangle (x - w, inner.getY(), x + w, inner.getY(), x, inner.getY() + 1.5f * w);
            g.setColour (juce::Colours::white);
            g.fillPath (tri);
            g.fillRect (x - 0.5f, inner.getY(), 1.0f, inner.getHeight());
        }
    }

    // Note cut (^^^) / note off (===): a short bar where the sound stops.
    static void drawCutOff (juce::Graphics& g, const pt::Cell& cl, juce::Rectangle<float> cell, juce::Colour col, int speed)
    {
        const auto inner = cell.reduced (juce::jmin (2.0f, cell.getWidth() * 0.08f), 2.0f);
        const float x = inner.getX() + inner.getWidth() * (float) juce::jmin (cl.delayTicks(), speed) / (float) speed;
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
                           true, cl.hasHit() && cl.retrigTicks() == 0 && cl.delayTicks() == d);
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
                if (id >= 100 && id < 200) { c.effect = 0; c.param = 0; c.setDelay (id - 100); }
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
