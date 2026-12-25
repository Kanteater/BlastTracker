#pragma once

// Impulse Tracker-style view of the same pattern the step view edits.
// Rows go down, one channel per lane, each cell "C-5 01 64 SD3":
// note, instrument, volume column, effect. If the pattern has notes off the grid, one more
// column says how far they are from their row in percent: +33 = late, -06 = early. A small
// number after the note says how many notes share the cell; double-click it to see them all.
// Keys follow Schism/IT:
//   piano keys Z S X D C ... / Q 2 W 3 E ...  enter a note (octave: / and *)
//   1 = note cut (^^^)   ` = note off (===)   . = clear the field
//   Ins / Del (or Cmd+I / Cmd+Backspace) = insert / delete a row in this channel
//   arrows, Tab / Shift+Tab, Page Up / Down, Home / End move the cursor

#include <JuceHeader.h>
#include "PluginProcessor.h"
#include "Colours.h"

class TrackerView : public juce::Component, private juce::Timer
{
public:
    explicit TrackerView (PIGTrackerAudioProcessor& p) : proc (p)
    {
        setWantsKeyboardFocus (true);
        startTimerHz (30);
    }

    bool follow = true;
    std::function<void()> onSettingsChanged;   // octave changed from the keyboard
    std::function<void (int, int)> onManyNotes;   // double click on a cell with more than one note: row, lane

    int getCursorRow() const { return cursorRow; }
    int getCursorLane() const { return cursorLane; }
    void cursorToTop()       { cursorRow = 0; lastPlayRow = -2; repaint(); }

    //==========================================================================
    void paint (juce::Graphics& g) override
    {
        namespace C = pt::colours;
        const auto& pat = proc.pattern();
        const int lanes = proc.numLanes();
        layout();

        g.fillAll (C::otherRow);
        g.setFont (font);

        // Channel headers in the lane colours.
        for (int l = 0; l < lanes; ++l)
        {
            auto r = juce::Rectangle<float> (chanX (l), 0.0f, (chars - 1.0f) * cw, (float) headerH).reduced (0.0f, 2.0f);
            g.setColour (proc.lane (l).colour);
            g.fillRect (r);
            g.setColour (juce::Colours::black);
            g.drawText (juce::String (l + 1).paddedLeft ('0', 2) + " " + proc.lane (l).name,
                        r.reduced (cw * 0.4f, 0.0f), juce::Justification::centredLeft, true);
        }

        const int visible = visibleRows();
        const int top = topRow();
        const int pr = playingRowHere();

        for (int i = 0; i < visible; ++i)
        {
            const int row = top + i;
            if (row >= pat.rows) break;
            const float y = (float) (headerH + i * rowH);
            const juce::Rectangle<float> rowRect (0.0f, y, (float) getWidth(), (float) rowH);

            g.setColour (C::rowShade (row, pat.rowsPerBeat, pat.rowsPerBar()));
            g.fillRect (rowRect);
            if (row == cursorRow) { g.setColour (juce::Colours::white.withAlpha (0.07f)); g.fillRect (rowRect); }
            if (row == pr)        { g.setColour (C::accent.withAlpha (0.22f)); g.fillRect (rowRect); }

            // Row number
            const bool beat = row % pat.rowsPerBeat == 0;
            g.setColour (beat ? C::text : C::dimText);
            g.drawText (juce::String (row).paddedLeft ('0', 3), juce::Rectangle<float> (0.0f, y, 3.0f * cw, (float) rowH),
                        juce::Justification::centredLeft, false);

            // Spreadsheet-style: every other channel slightly lighter.
            if ((proc.trackerColumns & 2) != 0)
                for (int l = 1; l < lanes; l += 2)
                {
                    g.setColour (juce::Colours::white.withAlpha (0.065f));
                    g.fillRect (juce::Rectangle<float> (chanX (l) - 0.5f * cw, y, chars * cw, (float) rowH));
                }

            for (int l = 0; l < lanes; ++l)
                drawCell (g, pat.at (row, l), l, chanX (l), y, row == cursorRow && l == cursorLane, pat.notesAt (row, l));
        }

        // Thin dividers in the gap between channels (and after the row numbers).
        if ((proc.trackerColumns & 1) != 0)
        {
            g.setColour (juce::Colour (0xff5a524a).withAlpha (0.55f));
            const float bottom = (float) juce::jmin (getHeight(), headerH + juce::jmin (visible, pat.rows - top) * rowH);
            for (int l = 0; l <= lanes; ++l)
            {
                const float x = std::round (chanX (l) - 0.5f * cw);
                g.fillRect (juce::Rectangle<float> (x, (float) headerH, 1.0f, bottom - (float) headerH));
            }
        }

        if (! hasKeyboardFocus (true))
        {
            g.setColour (C::dimText);
            g.drawText ("click to type", getLocalBounds().removeFromBottom (rowH).reduced (6, 0).toFloat(),
                        juce::Justification::centredRight, false);
        }
    }

    //==========================================================================
    bool keyPressed (const juce::KeyPress& key) override
    {
        const auto mods = key.getModifiers();
        const int code = key.getKeyCode();
        const auto& pat = proc.pattern();
        const int lanes = proc.numLanes();

        // Movement
        if (code == juce::KeyPress::upKey)       { moveRow (-1); return true; }
        if (code == juce::KeyPress::downKey)     { moveRow (1); return true; }
        if (code == juce::KeyPress::pageUpKey)   { moveRow (-pat.rowsPerBar()); return true; }
        if (code == juce::KeyPress::pageDownKey) { moveRow (pat.rowsPerBar()); return true; }
        if (code == juce::KeyPress::homeKey)     { cursorRow = 0; changed(); return true; }
        if (code == juce::KeyPress::endKey)      { cursorRow = pat.rows - 1; changed(); return true; }
        if (code == juce::KeyPress::leftKey)
        {
            if (--cursorPos < 0) { cursorPos = 7; cursorLane = (cursorLane + lanes - 1) % lanes; }
            changed(); return true;
        }
        if (code == juce::KeyPress::rightKey)
        {
            if (++cursorPos > 7) { cursorPos = 0; cursorLane = (cursorLane + 1) % lanes; }
            changed(); return true;
        }
        if (code == juce::KeyPress::tabKey)
        {
            cursorLane = (cursorLane + (mods.isShiftDown() ? lanes - 1 : 1)) % lanes;
            cursorPos = 0; changed(); return true;
        }

        // Insert / delete a row in this channel (IT's Ins / Del).
        if (code == juce::KeyPress::insertKey || (mods.isCommandDown() && code == 'I'))
        { proc.insertRow (cursorRow, cursorLane); changed(); return true; }
        if (code == juce::KeyPress::deleteKey || (mods.isCommandDown() && code == juce::KeyPress::backspaceKey))
        { proc.deleteRow (cursorRow, cursorLane); changed(); return true; }
        if (code == juce::KeyPress::backspaceKey) { clearField(); changed(); return true; }

        if (mods.isCommandDown() || mods.isCtrlDown() || mods.isAltDown()) return false;

        const juce::juce_wchar ch = juce::CharacterFunctions::toLowerCase (key.getTextCharacter());
        if (ch == '/') { proc.octave = juce::jmax (0, proc.octave - 1); settingsChanged(); return true; }
        if (ch == '*') { proc.octave = juce::jmin (9, proc.octave + 1); settingsChanged(); return true; }
        if (ch == '.') { clearField(); advance(); return true; }

        if (cursorPos == 0)                                   // note column
        {
            if (ch == '1') { setCutOff (pt::kNoteCut); return true; }
            if (ch == '`') { setCutOff (pt::kNoteOff); return true; }
            if (mods.isShiftDown()) return false;
            if (const int k = pianoKey (ch); k > 0)
            {
                const int note = juce::jlimit (0, 119, k - 1 + 12 * proc.octave);
                const int l = cursorLane;
                proc.editCell (cursorRow, l, [note, l] (pt::Cell& c)
                {
                    c.note = (int16_t) note;
                    if (c.instrument == 0) c.instrument = (uint8_t) (l + 1);
                });
                proc.previewNote (l, note, proc.pattern().at (cursorRow, l).vol());
                advance();
                return true;
            }
            return false;
        }

        if (cursorPos <= 4 && ch >= '0' && ch <= '9')         // instrument / volume: two decimal digits
        {
            const int d = (int) (ch - '0');
            const bool isVol = cursorPos >= 3;
            const bool tens = cursorPos == 1 || cursorPos == 3;
            proc.editCell (cursorRow, cursorLane, [=] (pt::Cell& c)
            {
                int v = isVol ? juce::jmax (0, (int) c.volume) : (int) c.instrument;
                v = tens ? d * 10 + v % 10 : (v / 10) * 10 + d;
                if (isVol) c.volume = (int8_t) juce::jlimit (0, 64, v);
                else       c.instrument = (uint8_t) juce::jlimit (0, 99, v);
            });
            if (tens) { ++cursorPos; changed(); }
            else      { --cursorPos; advance(); }
            return true;
        }

        if (cursorPos == 5 && ch >= 'a' && ch <= 'z')         // effect letter
        {
            const auto fx = (uint8_t) (ch - 'a' + 1);
            proc.editCell (cursorRow, cursorLane, [fx] (pt::Cell& c) { c.effect = fx; });
            cursorPos = 6; changed();
            return true;
        }

        if (cursorPos >= 6)                                   // effect parameter: two hex digits
        {
            const int h = juce::CharacterFunctions::getHexDigitValue (ch);
            if (h < 0) return false;
            const bool hi = cursorPos == 6;
            proc.editCell (cursorRow, cursorLane, [h, hi] (pt::Cell& c)
            {
                c.param = (uint8_t) (hi ? (h << 4) | (c.param & 0x0F) : (c.param & 0xF0) | h);
            });
            if (hi) { cursorPos = 7; changed(); }
            else    { cursorPos = 5; advance(); }
            return true;
        }
        return false;
    }

    void mouseDown (const juce::MouseEvent& e) override
    {
        grabKeyboardFocus();
        layout();
        if (e.mods.isPopupMenu()) { showStyleMenu(); return; }
        if (e.position.y < headerH) return;
        const int row = topRow() + (int) ((e.position.y - headerH) / rowH);
        if (row >= proc.pattern().rows) return;
        for (int l = 0; l < proc.numLanes(); ++l)
        {
            const float x0 = chanX (l);
            if (e.position.x >= x0 && e.position.x < x0 + chars * cw)
            {
                const int ch = (int) ((e.position.x - x0) / cw);
                static const int posOfChar[] = { 0, 0, 0, 1, 1, 2, 3, 3, 4, 5, 5, 6, 7, 7 };
                cursorLane = l;
                cursorPos = posOfChar[juce::jlimit (0, 13, ch)];
                if (e.getNumberOfClicks() > 1 && ch <= 3 && proc.pattern().notesAt (row, l) > 1 && onManyNotes)
                {
                    cursorRow = row;
                    changed();
                    onManyNotes (row, l);
                    return;
                }
                break;
            }
        }
        cursorRow = row;
        changed();
    }

    void mouseWheelMove (const juce::MouseEvent&, const juce::MouseWheelDetails& w) override
    {
        if (std::abs (w.deltaY) > 0.0f) moveRow (w.deltaY < 0 ? 3 : -3);
    }

    void showStyleMenu()
    {
        juce::PopupMenu m;
        m.addSectionHeader ("Channel separation");
        const char* names[] = { "None", "Dividers", "Stripes", "Both" };
        for (int i = 0; i < 4; ++i) m.addItem (i + 1, names[i], true, proc.trackerColumns == i);
        juce::Component::SafePointer<TrackerView> safe (this);
        m.showMenuAsync (juce::PopupMenu::Options().withTargetComponent (this).withMousePosition(), [safe] (int id)
        {
            if (safe == nullptr || id == 0) return;
            safe->proc.trackerColumns = id - 1;
            safe->repaint();
        });
    }

    void focusGained (FocusChangeType) override { repaint(); }
    void focusLost (FocusChangeType) override   { repaint(); }

private:
    PIGTrackerAudioProcessor& proc;
    int cursorRow = 0, cursorLane = 0, cursorPos = 0;   // pos: 0 note, 1-2 instrument, 3-4 volume, 5 effect, 6-7 parameter
    int lastPlayRow = -2;

    juce::Font font { juce::FontOptions (juce::Font::getDefaultMonospacedFontName(), 14.0f, juce::Font::plain) };
    float cw = 8.0f;
    float chars = 14.0f;                                // width of a channel, in characters: 18 with the percent column
    int rowH = 18, headerH = 22;

    void layout()
    {
        chars = proc.pattern().offGrid() ? 18.0f : 14.0f;
        cw = juce::jlimit (5.0f, 10.0f, (float) getWidth() / (4.0f + chars * (float) proc.numLanes()));
        font = juce::Font (juce::FontOptions (juce::Font::getDefaultMonospacedFontName(), cw * 1.62f, juce::Font::plain));
        rowH = (int) std::ceil (cw * 1.62f + 4.0f);
        headerH = rowH + 4;
    }

    float chanX (int lane) const { return (4.0f + chars * (float) lane) * cw; }
    int visibleRows() const      { return juce::jmax (1, (getHeight() - headerH) / rowH); }

    int playingRowHere() const
    {
        return proc.playPattern.load() == proc.editPatternIndex() ? proc.playRow.load() : -1;
    }

    // Keep the cursor in the middle of the screen, like IT.
    int topRow() const
    {
        const int visible = visibleRows();
        return juce::jlimit (0, juce::jmax (0, proc.pattern().rows - visible), cursorRow - visible / 2);
    }

    static int pianoKey (juce::juce_wchar ch)
    {
        // Same layout as Schism's kbd_get_note: low row from Z, high row from Q.
        static const char* low = "zsxdcvgbhnjm";
        for (int i = 0; low[i] != 0; ++i) if (low[i] == ch) return i + 1;
        static const char hi[] = { 'q', '2', 'w', '3', 'e', 'r', '5', 't', '6', 'y', '7', 'u', 'i', '9', 'o', '0', 'p' };
        for (int i = 0; i < (int) sizeof (hi); ++i) if (hi[i] == ch) return i + 13;
        return 0;
    }

    static juce::String noteName (int n)
    {
        if (n == pt::kNoteCut) return "^^^";
        if (n == pt::kNoteOff) return "===";
        if (n < 0 || n > 119)  return "...";
        static const char* names[] = { "C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-" };
        return juce::String (names[n % 12]) + juce::String (n / 12);
    }

    void drawCell (juce::Graphics& g, const pt::Cell& c, int lane, float x, float y, bool hasCursor, int notes)
    {
        namespace C = pt::colours;
        const juce::Colour empty (0xff4a443e);
        const juce::Colour volCol (0xff8fcf78);

        auto field = [&] (int charIndex, int width, const juce::String& text, juce::Colour col, bool isEmpty)
        {
            const juce::Rectangle<float> r (x + charIndex * cw, y, width * cw, (float) rowH);
            g.setColour (isEmpty ? empty : col);
            g.drawText (text, r, juce::Justification::centredLeft, false);
        };

        field (0, 3, noteName (c.note), c.isCutOrOff() ? C::text : proc.lane (lane).colour.brighter (0.3f), c.note < 0);
        field (4, 2, c.instrument == 0 ? ".." : juce::String (c.instrument).paddedLeft ('0', 2), C::text, c.instrument == 0);
        field (7, 2, c.volume < 0 ? ".." : juce::String (c.volume).paddedLeft ('0', 2), volCol, c.volume < 0);
        field (10, 3, c.effect == 0 ? "..." : juce::String::charToString ((juce::juce_wchar) ('A' + c.effect - 1))
                                                   + juce::String::toHexString (c.param).paddedLeft ('0', 2).toUpperCase(),
               C::accent, c.effect == 0);
        if (chars > 14.0f)
        {
            const int pc = c.percent();
            const bool on = ! c.hasNote() || c.nudge == 0.0f;
            field (14, 3, on ? juce::String ("...") : (c.nudge < 0 ? "-" : "+") + juce::String (juce::jmin (99, std::abs (pc))).paddedLeft ('0', 2),
                   juce::Colours::white.withAlpha (0.85f), on);
        }
        if (notes > 1)
        {
            // Small and high up, so it doesn't read as part of the instrument number.
            const juce::Rectangle<float> r (x + 2.95f * cw, y + 1.0f, cw * 0.85f, (float) rowH * 0.62f);
            g.setColour (C::accent);
            g.fillRect (r);
            g.setColour (juce::Colours::black);
            g.setFont (font.withHeight (font.getHeight() * 0.72f).boldened());
            g.drawText (notes > 9 ? juce::String ("+") : juce::String (notes), r, juce::Justification::centred, false);
            g.setFont (font);
        }

        if (hasCursor)
        {
            static const int charOfPos[] = { 0, 4, 5, 7, 8, 10, 11, 12 };
            const int w = cursorPos == 0 ? 3 : 1;
            const juce::Rectangle<float> r (x + charOfPos[cursorPos] * cw, y + 1.0f, w * cw, (float) rowH - 2.0f);
            if (hasKeyboardFocus (true))
            {
                g.setColour (C::accent.withAlpha (0.55f));
                g.fillRect (r);
            }
            g.setColour (C::accent);
            g.drawRect (r, 1.0f);
        }
    }

    void moveRow (int delta)
    {
        cursorRow = juce::jlimit (0, proc.pattern().rows - 1, cursorRow + delta);
        changed();
    }

    void advance()
    {
        cursorRow = juce::jlimit (0, proc.pattern().rows - 1, cursorRow + proc.editStep);
        changed();
    }

    void clearField()
    {
        const int pos = cursorPos;
        proc.editCell (cursorRow, cursorLane, [pos] (pt::Cell& c)
        {
            if (pos == 0)      { c.note = -1; c.instrument = 0; }
            else if (pos <= 2) c.instrument = 0;
            else if (pos <= 4) c.volume = -1;
            else               { c.effect = 0; c.param = 0; }
        });
    }

    void setCutOff (int which)
    {
        proc.editCell (cursorRow, cursorLane, [which] (pt::Cell& c) { c.note = (int16_t) which; c.instrument = 0; });
        advance();
    }

    void settingsChanged()
    {
        if (onSettingsChanged) onSettingsChanged();
        repaint();
    }

    void changed()
    {
        cursorRow = juce::jlimit (0, proc.pattern().rows - 1, cursorRow);
        repaint();
    }

    void timerCallback() override
    {
        const int pr = playingRowHere();
        if (follow && pr >= 0) cursorRow = pr;   // IT follow mode: the cursor rides the playhead
        if (pr != lastPlayRow) { lastPlayRow = pr; changed(); }
    }
};
