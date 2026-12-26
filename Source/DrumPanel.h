#pragma once

// The knobs of the selected lane, along the bottom of the window. Ten main ones;
// "More" opens the rest. A lane that plays a sample has none: there you can choose a
// drum, or have one made from the sample.

#include <JuceHeader.h>
#include "PluginProcessor.h"
#include "Colours.h"

// Asks for one line of text, on top of the plugin's own window. (JUCE's AlertWindow opens a window of its own, which can end up behind the DAW.)
class Question : public juce::Component
{
public:
    Question (const juce::String& what, const juce::String& yes, std::function<void (const juce::String&)> answer) : title (what), done (std::move (answer))
    {
        ok.setButtonText (yes);
        for (auto* c : std::initializer_list<juce::Component*> { &text, &ok, &cancel }) addAndMakeVisible (*c);
        text.setFont (juce::FontOptions (15.0f));
        text.onReturnKey = ok.onClick = [this] { finish (true); };
        text.onEscapeKey = cancel.onClick = [this] { finish (false); };
    }

    void start() { if (isShowing()) text.grabKeyboardFocus(); }

    void paint (juce::Graphics& g) override
    {
        namespace C = pt::colours;
        g.fillAll (juce::Colours::black.withAlpha (0.55f));
        g.setColour (C::panel); g.fillRect (box);
        g.setColour (C::accent); g.drawRect (box, 1);
        g.setColour (C::text); g.setFont (juce::FontOptions (15.0f));
        g.drawFittedText (title, box.reduced (16, 12).removeFromTop (22), juce::Justification::centredLeft, 1);
    }

    void resized() override
    {
        box = getLocalBounds().withSizeKeepingCentre (380, 130);
        auto r = box.reduced (16, 12); r.removeFromTop (28);
        text.setBounds (r.removeFromTop (28));
        r.removeFromTop (10);
        ok.setBounds (r.removeFromRight (120).withHeight (28)); r.removeFromRight (8); cancel.setBounds (r.removeFromRight (90).withHeight (28));
    }

    juce::TextEditor text;
    juce::TextButton ok, cancel { "Cancel" };

private:
    juce::String title;
    std::function<void (const juce::String&)> done;
    juce::Rectangle<int> box;

    void finish (bool yes)
    {
        if (! isVisible()) return;
        const auto typed = text.getText();
        setVisible (false);
        if (yes) done (typed);
    }
};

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
        for (auto* b : { &prev, &next, &name, &soft, &medium, &hard, &reset, &save, &more, &choose, &makeIt, &stop, &compare, &softHit, &noSoft }) addAndMakeVisible (b);
        prev.setTooltip ("The drum before this one in its folder"); next.setTooltip ("The next drum in its folder");
        name.setTooltip ("Choose a drum");
        soft.setTooltip ("Hear a hit at 30 %"); medium.setTooltip ("Hear a hit at 70 %"); hard.setTooltip ("Hear a hit at 100 %");
        reset.setTooltip ("Put every knob back to where this drum starts");
        save.setTooltip ("Save this drum with the knobs as they are now");
        more.setTooltip ("Show the other knobs");
        makeIt.setTooltip ("Work out a drum with knobs from this sample. It takes a few minutes in the background, an open hat or cymbal less than one; you can keep playing");
        makeIt.setColour (juce::TextButton::buttonColourId, pt::colours::barRow.brighter (0.3f));
        softHit.setTooltip ("A soft hit of the same hat or cymbal, if you have one. Soft hits then ring the way the real one does, and everything between is worked out. "
                            "Best is a clearly soft hit, but not the very softest. You can also drop the file here");
        noSoft.setTooltip ("Go without a soft hit");
        stop.setTooltip ("Stop making this drum");
        compare.setTooltip ("Switch between the drum and the lane's sample, to compare them");
        for (int i = 0; i < (int) pt::DrumMaker::kinds().size(); ++i) kind.addItem (pt::DrumMaker::kinds()[(size_t) i].name, i + 1);
        kind.setTooltip ("What the drum behaves like: how its tone follows the strength, and how much hits differ. For a sound that is neither, try both. "
                         "\"Crack stays\": soft hits keep their crack instead of losing it. \"Tom\" also suits congas and other drums with a note but no wires. \"Closed hat\" is for short metal, \"Open hat, cymbal\" for metal that rings on");
        strength.setRange (10, 100, 5);
        strength.setValue (80, juce::dontSendNotification);
        strength.setDoubleClickReturnValue (true, 80);
        strength.setSliderStyle (juce::Slider::LinearBar);
        strength.setTextValueSuffix (" %");
        strength.setColour (juce::Slider::trackColourId, pt::colours::beatRow.brighter (0.2f));
        strength.setTooltip ("How hard the hit in this sample was. The softer and harder ones are worked out from there. Most samples are fairly hard hits: 80 %");
        softStrength.setRange (0, 75, 5);
        softStrength.setValue (20, juce::dontSendNotification);
        softStrength.setSliderStyle (juce::Slider::LinearBar);
        softStrength.setTextValueSuffix (" %");
        softStrength.setColour (juce::Slider::trackColourId, pt::colours::beatRow.brighter (0.2f));
        softStrength.setTooltip ("How hard the soft hit was. Guessed from how much quieter its sample is");
        addAndMakeVisible (kind); addAndMakeVisible (strength); addAndMakeVisible (softStrength);
        kind.onChange    = [this] { layMaker(); repaint(); };
        softHit.onClick  = [this] { browseSoft(); };
        noSoft.onClick   = [this] { proc.clearSoftSample (lane()); forget(); layMaker(); repaint(); };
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
        makeIt.onClick = [this]
        {
            const auto error = proc.makeLaneDrum (lane(), kind.getSelectedId() - 1, (int) strength.getValue(), (int) softStrength.getValue());
            if (error.isNotEmpty() && onMessage) onMessage (error);
            tick();
        };
        stop.onClick    = [this] { proc.cancelLaneDrum (lane()); tick(); };
        compare.onClick = [this] { proc.compareLane (lane(), ! proc.lane (lane()).playSample); refresh(); };
        more.onClick   = [this] { proc.panelMore = more.getToggleState(); refresh(); if (onResize) onResize(); };
        refresh();
    }

    ~DrumPanel() override { detach(); }

    std::function<void()> onResize;       // the panel wants another height
    std::function<void (const juce::String&)> onMessage;

    int wantedHeight() const { return proc.panelMore ? kRow * 2 + kSwitches : kRow; }

    // "Floor Tom 2", "TomHi", "LTom" or "MIDTOM", but not "Phantom", "Custom" or "Bottom".
    static bool namesTom (const juce::String& n)
    {
        using C = juce::CharacterFunctions;
        for (int i = n.indexOfIgnoreCase ("tom"); i >= 0; i = n.indexOfIgnoreCase (i + 1, "tom"))
        {
            const auto before = i > 0 ? n[i - 1] : (juce::juce_wchar) ' ';
            if (! C::isLetter (before) || (C::isUpperCase (n[i]) && C::isLowerCase (before))) return true;
            const auto word = n.substring (0, i).toLowerCase().retainCharacters ("abcdefghijklmnopqrstuvwxyz _-");
            for (auto* w : { "hi", "high", "lo", "low", "mid", "floor", "rack" }) if (word.endsWith (w)) return true;
            if ((i == 1 || ! C::isLetter (n[i - 2])) && juce::String ("hlmfr").containsChar (C::toLowerCase (before))) return true;
        }
        return false;
    }

    // After the lane, its drum or the project changed.
    void refresh()
    {
        const auto& ln = proc.lane (lane());
        const bool drum = ln.playingDrum() != nullptr;
        if (shownLane != lane() || shownSample != ln.sampleTicket)          // another sample: guess what it is
        {
            shownSample = ln.sampleTicket;
            if (proc.softSample (lane()) != nullptr) softStrength.setValue (proc.likelySoftStrength (lane(), (int) strength.getValue()), juce::dontSendNotification);
            const auto n = ln.sample != nullptr ? ln.sample->name : ln.name;
            const bool snare = n.containsIgnoreCase ("sn") || n.containsIgnoreCase ("clap") || n.containsIgnoreCase ("rim")
                               || (lane() == 1 && ! n.containsIgnoreCase ("kick") && ! n.containsIgnoreCase ("bd"));
            const bool tom = namesTom (n) || n.containsIgnoreCase ("conga") || n.containsIgnoreCase ("bongo") || n.containsIgnoreCase ("timbale");
            const bool closed = n.containsIgnoreCase ("cl") && ! n.containsIgnoreCase ("clap");
            const bool ringing = n.containsIgnoreCase ("crash") || n.containsIgnoreCase ("ride") || n.containsIgnoreCase ("cymb") || n.containsIgnoreCase ("china") || n.containsIgnoreCase ("splash")
                                 || (! closed && (n.containsIgnoreCase ("ohh") || n.containsIgnoreCase ("o-h") || (n.containsIgnoreCase ("hat") && n.containsIgnoreCase ("op"))));
            const bool hat = n.containsIgnoreCase ("hat") || n.containsIgnoreCase ("hh");
            using M = pt::DrumMaker;
            kind.setSelectedId ((ringing ? (int) M::OpenHat : hat ? (int) M::ClosedHat : tom ? (int) M::Tom : snare ? (int) M::Snare : 0) + 1, juce::dontSendNotification);
        }
        if (shownLane != lane() || attached != drum) { detach(); shownLane = lane(); if (drum) attach(); attached = drum; }
        name.setButtonText (ln.name);
        more.setToggleState (proc.panelMore, juce::dontSendNotification);
        const bool wires = drum && ln.drum->recipe.wires, hat = drum && ln.drum->recipe.rings();
        for (int k = 0; k < knobs.size(); ++k)
        {
            knobs[k]->setVisible (drum && (k < pt::knobs::kMain || proc.panelMore));
            knobs[k]->setColour (juce::Slider::rotarySliderFillColourId, ln.colour);
            const bool on = (! pt::knobs::all()[(size_t) k].snareOnly || wires) && ! (hat && pt::knobs::notForHats (k));
            knobs[k]->setEnabled (on);
            knobs[k]->setAlpha (on ? 1.0f : 0.35f);
        }
        for (int k = 0; k < switches.size(); ++k)
        {
            switches[k]->setVisible (drum && proc.panelMore);
            switches[k]->setEnabled (! (hat && pt::knobs::notForHats (pt::knobs::kFirstSwitch + k)));
        }
        for (auto* b : { &reset, &save }) b->setEnabled (drum);
        choose.setVisible (! drum);
        compare.setVisible (ln.drum != nullptr && ln.sample != nullptr && ln.sample->builtIn < 0);
        compare.setButtonText (ln.playSample ? "Hear the drum" : "Hear the sample");
        making = proc.makerState (lane());
        layMaker();
        repaint();
    }

    // Called a few times a second: shows how the making goes.
    void tick()
    {
        const auto now = proc.makerState (lane());
        if (now == making) return;
        making = now;
        layMaker();
        repaint();
    }

    void chooseFrom (juce::Component& target)
    {
        juce::PopupMenu m, move;
        const auto files = addDrums (m, proc, lane(), 1000);
        const auto here = proc.laneDrumFile (lane());
        const auto places = addPlaces (move, here.getParentDirectory(), 100);
        move.addSeparator();
        move.addItem (3, "New folder...");
        m.addSeparator();
        m.addSubMenu (here.existsAsFile() ? "Move " + here.getFileNameWithoutExtension() + " to" : juce::String ("Move this drum to"), move, here.existsAsFile());
        m.addItem (1, "Load another drum...");
        m.addItem (2, "Show the drums in Finder");
        juce::Component::SafePointer<DrumPanel> safe (this);
        m.showMenuAsync (juce::PopupMenu::Options().withTargetComponent (&target), [safe, files, places] (int id)
        {
            if (safe == nullptr || id == 0) return;
            if (id >= 1000)     safe->load (files[id - 1000]);
            else if (id >= 100) safe->moveTo (places[id - 100]);
            else if (id == 3)   safe->askForFolder();
            else if (id == 2)   { const auto f = safe->proc.laneDrumFile (safe->lane()); if (f.existsAsFile()) f.revealToUser(); else { pt::drumfile::folder().createDirectory(); pt::drumfile::folder().startAsProcess(); } }
            else                safe->browse();
        });
    }

    // The user's drums as menu items, numbered from firstId, with a submenu for every folder. The one in use is ticked.
    static juce::Array<juce::File> addDrums (juce::PopupMenu& m, const PIGTrackerAudioProcessor& p, int laneIndex, int firstId)
    {
        juce::Array<juce::File> files;
        addFolder (m, pt::drumfile::folder(), p.laneDrumFile (laneIndex), firstId, files, 0);
        if (files.isEmpty()) m.addItem (firstId + 9999, "No drums in " + pt::drumfile::folder().getFullPathName(), false);
        return files;
    }

    // The folders a drum can be moved to, the same way.
    static juce::Array<juce::File> addPlaces (juce::PopupMenu& m, const juce::File& now, int firstId)
    {
        const auto home = pt::drumfile::folder();
        juce::Array<juce::File> places { home };
        m.addItem (firstId, "No folder", now != home, now == home);
        std::function<void (const juce::File&, int)> add = [&] (const juce::File& in, int depth)
        {
            for (const auto& f : pt::drumfile::folders (in))
            {
                if (places.size() >= 800) return;
                m.addItem (firstId + places.size(), f.getRelativePathFrom (home).replace ("/", " / "), now != f, now == f);
                places.add (f);
                if (depth + 1 < pt::drumfile::kDepth) add (f, depth + 1);
            }
        };
        add (home, 0);
        return places;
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
        g.drawText ("Hit", 14, 60, 30, 20, juce::Justification::centredLeft);
        if (ln.playingDrum() == nullptr) { paintMaker (g); return; }
        paintProgress (g, { 0, getHeight() - 3, getWidth(), 3 });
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
        compare.setBounds (left.removeFromTop (26).reduced (1, 2));

        auto right = getLocalBounds().withTrimmedTop (4).withTrimmedLeft (kLeft + 26).withTrimmedRight (8);
        choose.setBounds (right.getX(), 16, 130, 28);
        kind.setBounds (right.getX(), 62, 160, 26);
        strength.setBounds (kind.getRight() + 74, 62, 90, 26);
        makeIt.setBounds (strength.getRight() + 12, 62, 100, 26);
        stop.setBounds (right.getX() + 420, 62, 60, 26);
        softHit.setBounds (right.getX(), 96, 160, 26); noSoft.setBounds (softHit.getRight() + 74 + 90 + 12, 96, 26, 26); softStrength.setBounds (strength.getX(), 96, 90, 26);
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

    bool isInterestedInFileDrag (const juce::StringArray& f) override { return f.size() == 1 && (pt::drumfile::isDrum (juce::File (f[0])) || (softHit.isVisible() && juce::File (f[0]).hasFileExtension ("wav;aif;aiff;flac;it"))); }
    void fileDragEnter (const juce::StringArray&, int, int) override { dropHover = true; repaint(); }
    void fileDragExit (const juce::StringArray&) override { dropHover = false; repaint(); }
    void filesDropped (const juce::StringArray& f, int, int) override { dropHover = false; repaint(); const juce::File x (f[0]); if (pt::drumfile::isDrum (x)) load (x); else loadSoft (x); }

    // The samples of a tracker song as a menu. Returns what went wrong, or nothing; then takes the number of the one chosen.
    static juce::String askForTrackerSample (PIGTrackerAudioProcessor& p, const juce::File& f, const juce::String& question, juce::Component& target, std::function<void (int)> then)
    {
        juce::String error;
        const auto samples = p.trackerSamples (f, error);
        if (samples.empty()) return error;
        juce::PopupMenu m;
        m.addSectionHeader (f.getFileName() + ": " + question);
        for (const auto& s : samples)
        {
            auto text = juce::String (s.number).paddedLeft ('0', 2) + "  " + s.name;
            if (s.problem.isNotEmpty()) text << "  (" << s.problem << ")";
            else text << "    " << juce::String (s.seconds, 2) << " s" << (s.hits > 0 ? ", " + juce::String (s.hits) + (s.hits == 1 ? " hit" : " hits") : juce::String (", not used"));
            m.addItem (s.number, text, s.problem.isEmpty());
        }
        m.showMenuAsync (juce::PopupMenu::Options().withTargetComponent (&target), [then] (int id) { if (id > 0) then (id); });
        return error;
    }

    void loadSoft (const juce::File& f, int number = 0)
    {
        if (f.hasFileExtension ("it") && number == 0)
        {
            juce::Component::SafePointer<DrumPanel> safe (this);
            const auto error = askForTrackerSample (proc, f, "which one is the soft hit?", softHit, [safe, f] (int id) { if (safe != nullptr) safe->loadSoft (f, id); });
            if (error.isNotEmpty() && onMessage) onMessage (error);
            return;
        }
        const bool ok = proc.setSoftSample (lane(), f, number);
        if (onMessage) onMessage (ok ? juce::String() : "Couldn't read " + f.getFileName());
        if (ok) forget();
        if (ok) softStrength.setValue (proc.likelySoftStrength (lane(), (int) strength.getValue()), juce::dontSendNotification);
        layMaker(); repaint();
    }

    void moveTo (const juce::File& folder)
    {
        const auto error = proc.moveLaneDrum (lane(), folder);
        if (onMessage) onMessage (error.isNotEmpty() ? error : proc.lane (lane()).drum->name + " is now in " + folder.getFileName());
    }

    void askForFolder()
    {
        auto* window = findParentComponentOfClass<juce::AudioProcessorEditor>();
        if (window == nullptr) return;
        juce::Component::SafePointer<DrumPanel> safe (this);
        ask = std::make_unique<Question> ("Name of the new folder for " + proc.lane (lane()).name, "Move it there", [safe] (const juce::String& typed)
        {
            if (safe == nullptr) return;
            const auto n = juce::File::createLegalFileName (typed).trim().trimCharactersAtStart (".");
            if (n.isNotEmpty()) safe->moveTo (pt::drumfile::folder().getChildFile (n));
        });
        window->addAndMakeVisible (*ask);
        ask->setBounds (window->getLocalBounds());
        ask->start();
    }

private:
    static bool addFolder (juce::PopupMenu& m, const juce::File& f, const juce::File& now, int firstId, juce::Array<juce::File>& files, int depth)
    {
        bool ticked = false;
        if (depth < pt::drumfile::kDepth)
            for (const auto& sub : pt::drumfile::folders (f))
            {
                juce::PopupMenu inside;
                const int before = files.size();
                const bool here = addFolder (inside, sub, now, firstId, files, depth + 1);
                if (files.size() > before) m.addSubMenu (sub.getFileName(), inside, true, nullptr, here);          // empty ones only show under "Move to"
                ticked = ticked || here;
            }
        const auto loose = pt::drumfile::in (f);
        if (m.getNumItems() > 0 && ! loose.isEmpty()) m.addSeparator();
        for (const auto& d : loose)
        {
            m.addItem (firstId + files.size(), d.getFileNameWithoutExtension(), true, d == now);
            ticked = ticked || d == now;
            files.add (d);
        }
        return ticked;
    }

    void browse()
    {
        juce::Component::SafePointer<DrumPanel> safe (this);
        chooser = std::make_unique<juce::FileChooser> ("Load a drum", pt::drumfile::folder(), juce::String ("*") + pt::drumfile::kExtension);
        chooser->launchAsync (juce::FileBrowserComponent::openMode | juce::FileBrowserComponent::canSelectFiles, [safe] (const juce::FileChooser& fc)
        {
            if (safe != nullptr && fc.getResult() != juce::File()) safe->load (fc.getResult());
        });
    }

    void forget() { if (making.what == pt::DrumMaker::State::Failed) { proc.cancelLaneDrum (lane()); making = proc.makerState (lane()); } }          // what went wrong last time

    void browseSoft()
    {
        juce::Component::SafePointer<DrumPanel> safe (this);
        const auto* s = proc.lane (lane()).sample.get();
        chooser = std::make_unique<juce::FileChooser> ("Choose a soft hit of the same hat or cymbal", s != nullptr && s->file.existsAsFile() ? s->file.getParentDirectory() : juce::File(), "*.wav;*.aif;*.aiff;*.flac;*.it");
        chooser->launchAsync (juce::FileBrowserComponent::openMode | juce::FileBrowserComponent::canSelectFiles, [safe] (const juce::FileChooser& fc)
        {
            if (safe != nullptr && fc.getResult() != juce::File()) safe->loadSoft (fc.getResult());
        });
    }

    static constexpr int kRow = 138, kSwitches = 32, kLeft = 216;

    PIGTrackerAudioProcessor& proc;
    juce::TextButton prev { "<" }, next { ">" }, name, soft { "Soft" }, medium { "Medium" }, hard { "Hard" },
                     reset { "As made" }, save { "Save as..." }, more { "More" }, choose { "Choose a drum..." },
                     makeIt { "Make a drum" }, stop { "Stop" }, compare, softHit, noSoft { "x" };
    juce::ComboBox kind;
    juce::Slider strength, softStrength;
    pt::DrumMaker::State making;
    juce::uint32 shownSample = 0;
    juce::OwnedArray<juce::Slider> knobs;
    juce::OwnedArray<juce::ToggleButton> switches;
    juce::OwnedArray<juce::AudioProcessorValueTreeState::SliderAttachment> knobA;
    juce::OwnedArray<juce::AudioProcessorValueTreeState::ButtonAttachment> switchA;
    std::unique_ptr<juce::FileChooser> chooser;
    std::unique_ptr<Question> ask;
    int shownLane = -1;
    bool attached = false, dropHover = false;

    int lane() const { return juce::jlimit (0, proc.numLanes() - 1, proc.selectedLane); }

    bool working() const { return making.what == pt::DrumMaker::State::Working || making.what == pt::DrumMaker::State::Waiting; }

    void layMaker()
    {
        const bool here = proc.lane (lane()).playingDrum() == nullptr && pt::DrumMaker::available();
        for (auto* c : std::initializer_list<juce::Component*> { &kind, &strength, &makeIt }) c->setVisible (here && ! working());
        stop.setVisible (here && working());
        const auto* s = proc.softSample (lane());
        const bool hat = here && ! working() && pt::DrumMaker::isHat (kind.getSelectedId() - 1);
        softHit.setVisible (hat); noSoft.setVisible (hat && s != nullptr); softStrength.setVisible (hat && s != nullptr);
        softHit.setButtonText (s != nullptr ? s->name : juce::String ("Add a soft hit..."));
    }

    void paintProgress (juce::Graphics& g, juce::Rectangle<int> r)
    {
        if (making.what != pt::DrumMaker::State::Working) return;
        g.setColour (pt::colours::outside); g.fillRect (r);
        g.setColour (pt::colours::accent);  g.fillRect (r.withWidth (juce::roundToInt ((float) r.getWidth() * making.progress)));
    }

    void paintMaker (juce::Graphics& g)
    {
        namespace C = pt::colours;
        const int x = choose.getX();
        const bool failed = ! working() && making.what == pt::DrumMaker::State::Failed && pt::DrumMaker::available(), hat = softHit.isVisible();
        g.setColour (failed && hat ? juce::Colours::orangered : C::dimText);
        g.drawText (failed && hat ? making.text : working() ? "This lane plays its sample until the drum is ready." : pt::DrumMaker::available() ? "This lane plays a sample. Choose a drum with knobs, or make one from the sample:" : "This lane plays a sample. Choose a drum to shape it with knobs.",
                    choose.getRight() + 12, choose.getY(), 620, choose.getHeight(), juce::Justification::centredLeft);
        if (! pt::DrumMaker::available()) return;
        if (! working())
        {
            g.setColour (C::dimText);
            g.drawText ("struck at", kind.getRight() + 8, kind.getY(), 62, kind.getHeight(), juce::Justification::centred);
            if (noSoft.isVisible()) g.drawText ("struck at", softHit.getRight() + 8, softHit.getY(), 62, softHit.getHeight(), juce::Justification::centred);
            else if (hat) g.drawText ("Optional. Soft hits then sound like the real ones", softHit.getRight() + 12, softHit.getY(), 420, softHit.getHeight(), juce::Justification::centredLeft);
            if (failed && ! hat)
            {
                g.setColour (juce::Colours::orangered);
                g.drawFittedText (making.text, x, 94, getWidth() - x - 12, 34, juce::Justification::topLeft, 2);
            }
            return;
        }
        juce::String t = making.text;
        if (const int s = making.secondsLeft; s >= 0) t << (s > 90 ? ", about " + juce::String ((s + 30) / 60) + " minutes left" : s > 45 ? juce::String (", about a minute left") : juce::String (", less than a minute left"));
        g.setColour (C::text);
        g.drawText (t, x, 58, 410, 16, juce::Justification::centredLeft);
        paintProgress (g, { x, 78, 410, 8 });
        g.setColour (C::dimText);
        g.drawText ("You can keep playing, or start another one. The lane switches to the drum when it's done.", x, 94, 600, 16, juce::Justification::centredLeft);
    }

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
        const auto now = proc.laneDrumFile (lane());
        const auto dir = now.existsAsFile() ? now.getParentDirectory() : pt::drumfile::folderFor (ln.drum->kind);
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
