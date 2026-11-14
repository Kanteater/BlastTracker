#pragma once

// The song's order list: which pattern plays in which order (used in song mode).
// Click an entry to select it and open its pattern. Keys when focused:
//   Up / Down select, + / - change the pattern number, digits type it,
//   Ins / Del insert or delete an entry.

#include <JuceHeader.h>
#include "PluginProcessor.h"
#include "Colours.h"

class OrderList : public juce::Component, private juce::Timer
{
public:
    explicit OrderList (PIGTrackerAudioProcessor& p) : proc (p)
    {
        setWantsKeyboardFocus (true);
        startTimerHz (15);
    }

    std::function<void()> onEdited;   // the editor refreshes its pattern controls
    int selected = 0;

    void select (int i)
    {
        selected = juce::jlimit (0, (int) proc.song().order.size() - 1, i);
        typed.clear();
        proc.setEditPattern (proc.song().order[(size_t) selected]);
        edited();
    }

    void changeSelected (int delta)
    {
        const int cur = proc.song().order[(size_t) selected];
        proc.setOrderPattern (selected, cur + delta);
        proc.setEditPattern (proc.song().order[(size_t) selected]);
        edited();
    }

    void insertEntry() { proc.insertOrder (selected); edited(); }
    void deleteEntry() { proc.deleteOrder (selected); selected = juce::jmin (selected, (int) proc.song().order.size() - 1); edited(); }

    void paint (juce::Graphics& g) override
    {
        namespace C = pt::colours;
        g.fillAll (C::otherRow);
        g.setFont (juce::FontOptions (juce::Font::getDefaultMonospacedFontName(), 13.0f, juce::Font::plain));

        auto r = getLocalBounds();
        g.setColour (C::panel);
        g.fillRect (r.removeFromTop (rowH + 4));
        g.setColour (C::dimText);
        g.drawText ("Ord Pat", getLocalBounds().removeFromTop (rowH + 4).reduced (6, 0), juce::Justification::centredLeft);

        const auto& order = proc.song().order;
        const int playing = proc.playOrder.load();
        const int visible = r.getHeight() / rowH;
        first = juce::jlimit (0, juce::jmax (0, (int) order.size() - visible), juce::jmin (first, selected));
        if (selected >= first + visible) first = selected - visible + 1;

        for (int i = 0; i < visible && first + i < (int) order.size(); ++i)
        {
            const int idx = first + i;
            auto row = r.removeFromTop (rowH);
            if (idx == selected)
            {
                g.setColour (hasKeyboardFocus (false) ? C::barRow.brighter (0.2f) : C::barRow);
                g.fillRect (row);
            }
            g.setColour (idx == playing ? C::accent : (order[(size_t) idx] == proc.editPatternIndex() ? C::text : C::dimText));
            g.drawText (juce::String (idx).paddedLeft ('0', 3) + " " + juce::String (order[(size_t) idx]).paddedLeft ('0', 3),
                        row.reduced (6, 0), juce::Justification::centredLeft);
            if (idx == playing) g.drawText (">", row.reduced (2, 0), juce::Justification::centredRight);
        }
    }

    void mouseDown (const juce::MouseEvent& e) override
    {
        grabKeyboardFocus();
        const int i = first + (e.y - (rowH + 4)) / rowH;
        if (e.y > rowH + 4 && i < (int) proc.song().order.size()) select (i);
    }

    void mouseWheelMove (const juce::MouseEvent&, const juce::MouseWheelDetails& w) override
    {
        first = juce::jmax (0, first + (w.deltaY < 0 ? 2 : -2));
        repaint();
    }

    bool keyPressed (const juce::KeyPress& key) override
    {
        const int code = key.getKeyCode();
        const auto ch = key.getTextCharacter();
        if (code == juce::KeyPress::upKey)   { select (selected - 1); return true; }
        if (code == juce::KeyPress::downKey) { select (selected + 1); return true; }
        if (code == juce::KeyPress::insertKey || (key.getModifiers().isCommandDown() && code == 'I')) { insertEntry(); return true; }
        if (code == juce::KeyPress::deleteKey || code == juce::KeyPress::backspaceKey) { deleteEntry(); return true; }
        if (ch == '+' || ch == '=') { changeSelected (1); return true; }
        if (ch == '-')              { changeSelected (-1); return true; }
        if (ch >= '0' && ch <= '9')
        {
            typed << juce::String::charToString (ch);
            if (typed.length() > 3) typed = typed.getLastCharacters (3);
            proc.setOrderPattern (selected, typed.getIntValue());
            proc.setEditPattern (proc.song().order[(size_t) selected]);
            edited();
            return true;
        }
        return false;
    }

    void focusGained (FocusChangeType) override { repaint(); }
    void focusLost (FocusChangeType) override   { typed.clear(); repaint(); }

private:
    PIGTrackerAudioProcessor& proc;
    static constexpr int rowH = 18;
    int first = 0;
    int lastPlaying = -2;
    juce::String typed;

    void edited() { repaint(); if (onEdited) onEdited(); }

    void timerCallback() override
    {
        const int p = proc.playOrder.load();
        if (p != lastPlaying) { lastPlaying = p; if (p >= 0) selected = p; repaint(); }
    }
};
