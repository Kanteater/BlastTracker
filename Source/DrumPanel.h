#pragma once

// The knobs of the selected lane, along the bottom of the window. Ten main ones;
// "More" opens the rest. A lane that plays a sample has none: it shows how to get them.

#include <JuceHeader.h>
#include "PluginProcessor.h"
#include "Colours.h"

class DrumPanel : public juce::Component, public juce::FileDragAndDropTarget
{
public:
    explicit DrumPanel (PIGTrackerAudioProcessor& p) : proc (p)
    {
        namespace K = pt::knobs;
        for (int k = 0; k < K::Count; ++k)
        {
            const auto& d = K::all()[(size_t) k];
            if (K::isSwitch (k))
            {
                auto* b = switches.add (new juce::ToggleButton (d.name));
                b->setTooltip (d.tip);
                addChildComponent (b);
                continue;
            }
            auto* s = knobs.add (new juce::Slider (juce::Slider::RotaryHorizontalVerticalDrag, juce::Slider::TextBoxBelow));
            s->setTooltip (juce::String (d.tip) + ". Double-click: as made");
            s->setColour (juce::Slider::textBoxOutlineColourId, juce::Colours::transparentBlack);
            s->setColour (juce::Slider::textBoxTextColourId, pt::colours::text);
            addChildComponent (s);
        }
        for (auto* b : { &prev, &next, &name, &soft, &medium, &hard, &reset, &save, &more, &choose }) addAndMakeVisible (b);
        prev.setTooltip ("The drum before this one in its folder"); next.setTooltip ("The next drum in its folder");
        name.setTooltip ("Choose a drum");
        soft.setTooltip ("Hear a hit at 30 %"); medium.setTooltip ("Hear a hit at 70 %"); hard.setTooltip ("Hear a hit at 100 %");
        reset.setTooltip ("Put every knob back to where this drum starts");
        save.setTooltip ("Save this drum with the knobs as they are now");
        more.setTooltip ("Show the other knobs");
        more.setClickingTogglesState (true);
        more.setColour (juce::TextButton::buttonOnColourId, pt::colours::barRow.brighter (0.3f));
        prev.onClick   = [this] { step (-1); };
        next.onClick   = [this] { step (1); };
        name.onClick   = [this] { chooseFrom (name); };
        choose.onClick = [this] { chooseFrom (choose); };
        soft.onClick   = [this] { proc.hitLane (lane(), 19); };
        medium.onClick = [this] { proc.hitLane (lane(), 45); };
        hard.onClick   = [this] { proc.hitLane (lane(), 64); };
        reset.onClick  = [this] { proc.resetLaneDrum (lane()); };
        save.onClick   = [this] { saveAs(); };
        more.onClick   = [this] { proc.panelMore = more.getToggleState(); refresh(); if (onResize) onResize(); };
        refresh();
    }

    ~DrumPanel() override { detach(); }

    std::function<void()> onResize;       // the panel wants another height
    std::function<void (const juce::String&)> onMessage;

    int wantedHeight() const { return proc.panelMore ? kRow * 2 + kSwitches : kRow; }

    // After the lane, its drum or the project changed.
    void refresh()
    {
        const auto& ln = proc.lane (lane());
        const bool drum = ln.drum != nullptr;
        if (shownLane != lane() || attached != drum) { detach(); shownLane = lane(); if (drum) attach(); attached = drum; }
        name.setButtonText (ln.name);
        more.setToggleState (proc.panelMore, juce::dontSendNotification);
        const bool wires = drum && ln.drum->recipe.wires;
        for (int k = 0; k < knobs.size(); ++k)
        {
            knobs[k]->setVisible (drum && (k < pt::knobs::kMain || proc.panelMore));
            knobs[k]->setColour (juce::Slider::rotarySliderFillColourId, ln.colour);
            const bool on = ! pt::knobs::all()[(size_t) k].snareOnly || wires;
            knobs[k]->setEnabled (on);
            knobs[k]->setAlpha (on ? 1.0f : 0.35f);
        }
        for (auto* b : switches) b->setVisible (drum && proc.panelMore);
        for (auto* b : { &reset, &save }) b->setEnabled (drum);
        choose.setVisible (! drum);
        repaint();
    }

    void chooseFrom (juce::Component& target)
    {
        juce::PopupMenu m;
        const auto files = addDrums (m, proc, lane(), 1);
        m.addSeparator();
        m.addItem (-1, "Load another drum...");
        juce::Component::SafePointer<DrumPanel> safe (this);
        m.showMenuAsync (juce::PopupMenu::Options().withTargetComponent (&target), [safe, files] (int id)
        {
            if (safe == nullptr || id == 0) return;
            if (id > 0) { safe->load (files[id - 1]); return; }
            safe->chooser = std::make_unique<juce::FileChooser> ("Load a drum", pt::drumfile::folder(), juce::String ("*") + pt::drumfile::kExtension);
            safe->chooser->launchAsync (juce::FileBrowserComponent::openMode | juce::FileBrowserComponent::canSelectFiles, [safe] (const juce::FileChooser& fc)
            {
                if (safe != nullptr && fc.getResult() != juce::File()) safe->load (fc.getResult());
            });
        });
    }

    // The drums in the user's folder as menu items, numbered from firstId. The one in use is ticked.
    static juce::Array<juce::File> addDrums (juce::PopupMenu& m, const PIGTrackerAudioProcessor& p, int laneIndex, int firstId)
    {
        const auto files = PIGTrackerAudioProcessor::drumFiles (pt::drumfile::folder());
        const auto& ln = p.lane (laneIndex);
        for (int i = 0; i < files.size(); ++i)
            m.addItem (firstId + i, files[i].getFileNameWithoutExtension(), true, ln.drum != nullptr && ln.drum->file == files[i]);
        if (files.isEmpty()) m.addItem (firstId + 9999, "No drums in " + pt::drumfile::folder().getFullPathName(), false);
        return files;
    }

    void paint (juce::Graphics& g) override
    {
        namespace C = pt::colours;
        const auto& ln = proc.lane (lane());
        g.fillAll (C::panel);
        g.setColour (C::gridLine); g.fillRect (0, 0, getWidth(), 2);
        g.setColour (ln.colour); g.fillRect (0, 2, 6, getHeight() - 2);
        if (dropHover) { g.setColour (C::accent); g.drawRect (getLocalBounds(), 2); }

        g.setFont (juce::FontOptions (13.0f));
        g.setColour (C::dimText);
        g.drawText ("Lane " + juce::String (lane() + 1), 14, 8, 60, 18, juce::Justification::centredLeft);
        g.drawText ("Hit", 14, 62, 30, 20, juce::Justification::centredLeft);
        if (ln.drum == nullptr)
        {
            g.drawText ("This lane plays a sample. Choose a drum to shape it with knobs.", choose.getBounds().translated (choose.getWidth() + 12, 0).withWidth (520),
                        juce::Justification::centredLeft);
            return;
        }
        g.setColour (C::text);
        for (int k = 0; k < knobs.size(); ++k)
            if (knobs[k]->isVisible())
            {
                g.setColour (knobs[k]->isEnabled() ? C::text : C::dimText.withAlpha (0.5f));
                g.drawText (pt::knobs::all()[(size_t) k].name, knobs[k]->getBounds().withHeight (16).translated (0, -16).expanded (6, 0), juce::Justification::centred);
            }
    }

    void resized() override
    {
        auto r = getLocalBounds().withTrimmedTop (4).withTrimmedLeft (12);
        auto left = r.withHeight (kRow - 4).removeFromLeft (kLeft);
        auto a = left.removeFromTop (26); a.removeFromLeft (56);
        more.setBounds (a.removeFromRight (62).reduced (0, 2));
        auto b = left.removeFromTop (28);
        prev.setBounds (b.removeFromLeft (26).reduced (0, 2)); next.setBounds (b.removeFromRight (26).reduced (0, 2)); name.setBounds (b.reduced (3, 2));
        auto c = left.removeFromTop (26); c.removeFromLeft (32);
        const int w = c.getWidth() / 3;
        soft.setBounds (c.removeFromLeft (w).reduced (1, 2)); medium.setBounds (c.removeFromLeft (w).reduced (1, 2)); hard.setBounds (c.reduced (1, 2));
        auto d = left.removeFromTop (26);
        reset.setBounds (d.removeFromLeft (d.getWidth() / 2).reduced (1, 2)); save.setBounds (d.reduced (1, 2));

        auto right = getLocalBounds().withTrimmedTop (4).withTrimmedLeft (kLeft + 26).withTrimmedRight (8);
        choose.setBounds (right.getX(), 40, 130, 28);
        auto lay = [this] (juce::Rectangle<int> row, int from, int to)
        {
            row.removeFromTop (18);
            const float each = (float) row.getWidth() / (float) (to - from);
            for (int k = from; k < to; ++k)
            {
                const juce::Rectangle<int> cell (row.getX() + juce::roundToInt ((float) (k - from) * each), row.getY(), juce::roundToInt (each), row.getHeight());
                knobs[k]->setTextBoxStyle (juce::Slider::TextBoxBelow, false, juce::jmin (70, cell.getWidth() - 2), 16);
                knobs[k]->setBounds (cell.reduced (2, 0));
            }
        };
        lay (right.removeFromTop (kRow - 6), 0, pt::knobs::kMain);
        if (! proc.panelMore) return;
        auto second = getLocalBounds().withTrimmedTop (kRow).withTrimmedLeft (14).withTrimmedRight (8);
        lay (second.removeFromTop (kRow - 6), pt::knobs::kMain, knobs.size());
        second.removeFromTop (6);
        const int each = second.getWidth() / juce::jmax (1, switches.size());
        for (auto* s : switches) s->setBounds (second.removeFromLeft (each).withHeight (24));
    }

    bool isInterestedInFileDrag (const juce::StringArray& f) override { return f.size() == 1 && pt::drumfile::isDrum (juce::File (f[0])); }
    void fileDragEnter (const juce::StringArray&, int, int) override { dropHover = true; repaint(); }
    void fileDragExit (const juce::StringArray&) override { dropHover = false; repaint(); }
    void filesDropped (const juce::StringArray& f, int, int) override { dropHover = false; load (juce::File (f[0])); }

private:
    static constexpr int kRow = 118, kSwitches = 32, kLeft = 216;

    PIGTrackerAudioProcessor& proc;
    juce::TextButton prev { "<" }, next { ">" }, name, soft { "Soft" }, medium { "Medium" }, hard { "Hard" },
                     reset { "As made" }, save { "Save as..." }, more { "More" }, choose { "Choose a drum..." };
    juce::OwnedArray<juce::Slider> knobs;
    juce::OwnedArray<juce::ToggleButton> switches;
    juce::OwnedArray<juce::AudioProcessorValueTreeState::SliderAttachment> knobA;
    juce::OwnedArray<juce::AudioProcessorValueTreeState::ButtonAttachment> switchA;
    std::unique_ptr<juce::FileChooser> chooser;
    int shownLane = -1;
    bool attached = false, dropHover = false;

    int lane() const { return juce::jlimit (0, proc.numLanes() - 1, proc.selectedLane); }

    void detach() { knobA.clear(); switchA.clear(); }

    void attach()
    {
        namespace K = pt::knobs;
        for (int k = 0; k < K::Count; ++k)
        {
            const auto id = PIGTrackerAudioProcessor::knobParamId (lane(), k);
            if (K::isSwitch (k)) switchA.add (new juce::AudioProcessorValueTreeState::ButtonAttachment (proc.params, id, *switches[k - K::kFirstSwitch]));
            else                 knobA.add (new juce::AudioProcessorValueTreeState::SliderAttachment (proc.params, id, *knobs[k]));
        }
        setReturns();
    }

    void setReturns()          // double-click goes back to where this drum starts
    {
        const auto& ln = proc.lane (lane());
        if (ln.drum == nullptr) return;
        for (int k = 0; k < knobs.size(); ++k)
        {
            const auto& d = pt::knobs::all()[(size_t) k];
            const auto* v = ln.drum->start.getVarPointer (d.id);
            knobs[k]->setDoubleClickReturnValue (true, v != nullptr ? (double) *v : (double) d.normal);
        }
    }

    void load (const juce::File& f)
    {
        if (! proc.loadLaneDrum (lane(), f)) { if (onMessage) onMessage ("Couldn't read " + f.getFileName()); return; }
        refresh(); setReturns();
    }

    void step (int by)
    {
        if (! proc.stepLaneDrum (lane(), by)) { if (onMessage) onMessage ("No drums in " + pt::drumfile::folder().getFullPathName()); return; }
        refresh(); setReturns();
    }

    void saveAs()
    {
        const auto& ln = proc.lane (lane());
        if (ln.drum == nullptr) return;
        const auto dir = ln.drum->file.existsAsFile() ? ln.drum->file.getParentDirectory() : pt::drumfile::folder();
        chooser = std::make_unique<juce::FileChooser> ("Save this drum", dir.getNonexistentChildFile (ln.name, pt::drumfile::kExtension, false),
                                                       juce::String ("*") + pt::drumfile::kExtension);
        juce::Component::SafePointer<DrumPanel> safe (this);
        chooser->launchAsync (juce::FileBrowserComponent::saveMode | juce::FileBrowserComponent::canSelectFiles | juce::FileBrowserComponent::warnAboutOverwriting,
                              [safe] (const juce::FileChooser& fc)
        {
            if (safe == nullptr || fc.getResult() == juce::File()) return;
            const auto f = fc.getResult().withFileExtension (pt::drumfile::kExtension);
            const bool ok = safe->proc.saveLaneDrum (safe->lane(), f);
            if (safe->onMessage) safe->onMessage (ok ? "Saved " + f.getFileNameWithoutExtension() : "Couldn't save " + f.getFileName());
            safe->refresh(); safe->setReturns();
        });
    }
};
