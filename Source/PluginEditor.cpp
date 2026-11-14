#include "PluginEditor.h"
#include "BuiltInKit.h"
#include "Colours.h"

namespace C = pt::colours;

namespace
{
    constexpr int kStripW = 270;
    constexpr int kTopH   = 76;

    juce::File defaultSampleFolder()
    {
        auto f = juce::File::getSpecialLocation (juce::File::userMusicDirectory).getChildFile ("Instrument Samples");
        return f.isDirectory() ? f : juce::File::getSpecialLocation (juce::File::userMusicDirectory);
    }

    void setupKnob (juce::Slider& s, const juce::String& tip)
    {
        s.setSliderStyle (juce::Slider::RotaryHorizontalVerticalDrag);
        s.setTextBoxStyle (juce::Slider::NoTextBox, false, 0, 0);
        s.setTooltip (tip);
        s.setPopupDisplayEnabled (true, true, nullptr);
    }

    void setupIncDec (juce::Slider& s, double lo, double hi)
    {
        s.setSliderStyle (juce::Slider::IncDecButtons);
        s.setTextBoxStyle (juce::Slider::TextBoxLeft, false, 40, 22);
        s.setRange (lo, hi, 1.0);
        s.setIncDecButtonsMode (juce::Slider::incDecButtonsDraggable_Vertical);
    }
}

//==============================================================================
LaneStrip::LaneStrip (PIGTrackerAudioProcessor& p, int laneIndex) : proc (p), lane (laneIndex)
{
    addAndMakeVisible (nameButton);
    nameButton.setTooltip ("Click to load a sample, or drop an audio file here");
    nameButton.onClick = [this] { showMenu(); };

    setupKnob (vol, "Volume");
    setupKnob (pan, "Pan");
    setupKnob (vel, "Velocity sensitivity for MIDI input (0 = always full)");
    for (auto* s : { &vol, &pan, &vel }) addAndMakeVisible (*s);

    using A = juce::AudioProcessorValueTreeState::SliderAttachment;
    volA = std::make_unique<A> (proc.params, PIGTrackerAudioProcessor::laneParamId (lane, "vol"), vol);
    panA = std::make_unique<A> (proc.params, PIGTrackerAudioProcessor::laneParamId (lane, "pan"), pan);
    velA = std::make_unique<A> (proc.params, PIGTrackerAudioProcessor::laneParamId (lane, "vel"), vel);
    vol.setDoubleClickReturnValue (true, 0.0);
    pan.setDoubleClickReturnValue (true, 0.0);
    vel.setDoubleClickReturnValue (true, 0.7);
    refresh();
}

void LaneStrip::refresh()
{
    const auto& ln = proc.lane (lane);
    nameButton.setButtonText (ln.name);
    nameButton.setColour (juce::TextButton::buttonColourId, C::panel);
    nameButton.setColour (juce::TextButton::textColourOffId, ln.name.startsWith ("missing") ? juce::Colours::orangered : C::text);
    for (auto* s : { &vol, &pan, &vel })
        s->setColour (juce::Slider::rotarySliderFillColourId, ln.colour);
    repaint();
}

void LaneStrip::paint (juce::Graphics& g)
{
    const auto& ln = proc.lane (lane);
    g.setColour (lane % 2 == 0 ? C::background : C::background.brighter (0.04f));
    g.fillRect (getLocalBounds());
    g.setColour (ln.colour);
    g.fillRect (getLocalBounds().removeFromLeft (6).reduced (0, 2));
    if (dropHover) { g.setColour (C::accent); g.drawRect (getLocalBounds(), 2); }
}

void LaneStrip::resized()
{
    auto r = getLocalBounds().reduced (2);
    r.removeFromLeft (8);
    const int k = juce::jmin (38, r.getHeight() + 6);
    vel.setBounds (r.removeFromRight (k));
    pan.setBounds (r.removeFromRight (k));
    vol.setBounds (r.removeFromRight (k));
    nameButton.setBounds (r.reduced (2, juce::jmax (2, (r.getHeight() - 26) / 2)));
}

bool LaneStrip::isInterestedInFileDrag (const juce::StringArray& files)
{
    return files.size() == 1 && juce::File (files[0]).hasFileExtension ("wav;aif;aiff;flac");
}

void LaneStrip::filesDropped (const juce::StringArray& files, int, int)
{
    dropHover = false;
    proc.loadLaneSample (lane, juce::File (files[0]));
    refresh();
}

void LaneStrip::showMenu()
{
    juce::PopupMenu builtIns, m;
    for (int i = 0; i < pt::kit::kNumBuiltIns; ++i)
    {
        if (i == pt::kit::kNumSounds) builtIns.addSeparator();
        const auto& cur = proc.lane (lane);
        builtIns.addItem (100 + i, pt::kit::soundName (i), true, cur.sample && cur.sample->builtIn == i);
    }

    const auto& ln = proc.lane (lane);
    m.addSectionHeader ("Lane " + juce::String (lane + 1) + "  (MIDI note " + juce::String (ln.midiNote) + " "
                        + juce::MidiMessage::getMidiNoteName (ln.midiNote, true, true, 3) + ")");
    m.addItem (1, "Load sample...");
    m.addSubMenu ("Built-in sound", builtIns);

    juce::Component::SafePointer<LaneStrip> safe (this);
    m.showMenuAsync (juce::PopupMenu::Options().withTargetComponent (&nameButton), [safe] (int id)
    {
        if (safe == nullptr || id == 0) return;
        if (id >= 100) { safe->proc.useBuiltInSound (safe->lane, id - 100); safe->refresh(); return; }

        const auto& cur = safe->proc.lane (safe->lane);
        const auto start = (cur.sample && cur.sample->file.existsAsFile()) ? cur.sample->file.getParentDirectory()
                                                                          : defaultSampleFolder();
        safe->chooser = std::make_unique<juce::FileChooser> ("Load a sample for lane " + juce::String (safe->lane + 1),
                                                             start, "*.wav;*.aif;*.aiff;*.flac");
        safe->chooser->launchAsync (juce::FileBrowserComponent::openMode | juce::FileBrowserComponent::canSelectFiles,
                                    [safe] (const juce::FileChooser& fc)
        {
            if (safe == nullptr || fc.getResult() == juce::File()) return;
            safe->proc.loadLaneSample (safe->lane, fc.getResult());
            safe->refresh();
        });
    });
}

//==============================================================================
PIGTrackerAudioProcessorEditor::PIGTrackerAudioProcessorEditor (PIGTrackerAudioProcessor& p)
    : AudioProcessorEditor (&p), proc (p), stepView (p)
{
    lnf.setColourScheme ({ 0xff24201d, 0xff181614, 0xff24201d, 0xff5a3f36, 0xffd8d0c4, 0xffd8a04a,
                           0xffffffff, 0xff34302c, 0xffd8d0c4 });
    setLookAndFeel (&lnf);

    using BA = juce::AudioProcessorValueTreeState::ButtonAttachment;
    using SA = juce::AudioProcessorValueTreeState::SliderAttachment;

    playButton.setClickingTogglesState (true);
    playButton.setColour (juce::TextButton::buttonOnColourId, C::barRow.brighter (0.3f));
    playButton.setTooltip ("Play/stop in free mode (when Sync is off)");
    playA = std::make_unique<BA> (proc.params, "play", playButton);
    syncA = std::make_unique<BA> (proc.params, "sync", syncButton);
    syncButton.setTooltip ("On: follow the host's tempo, play/stop and position. Off: use our own BPM and Play.");

    bpmSlider.setSliderStyle (juce::Slider::LinearBar);
    bpmSlider.setTextValueSuffix (" BPM");
    bpmA = std::make_unique<SA> (proc.params, "bpm", bpmSlider);
    bpmSlider.setNumDecimalPlacesToDisplay (1);

    masterSlider.setSliderStyle (juce::Slider::LinearBar);
    masterSlider.setTextValueSuffix (" dB");
    masterA = std::make_unique<SA> (proc.params, "master", masterSlider);
    masterSlider.setTooltip ("Master volume");
    masterSlider.setDoubleClickReturnValue (true, 0.0);

    for (auto* l : { &bpmLabel, &posLabel, &statusLabel, &pageLabel })
    {
        l->setColour (juce::Label::textColourId, C::text);
        l->setFont (juce::FontOptions (juce::Font::getDefaultMonospacedFontName(), 13.0f, juce::Font::plain));
    }
    statusLabel.setColour (juce::Label::textColourId, C::dimText);
    pageLabel.setJustificationType (juce::Justification::centred);

    setupIncDec (rpbSlider, 1, 32);
    setupIncDec (bpbSlider, 1, 32);
    setupIncDec (lenSlider, 1, pt::kMaxRows);
    rpbSlider.setTooltip ("Rows per beat = grid density (4 = 16ths, 8 = 32nds, 3 or 6 = triplets). Hits keep their timing.");
    bpbSlider.setTooltip ("Beats per bar. One page = one bar.");
    lenSlider.setTooltip ("Pattern length in rows (1-200)");
    rpbSlider.onValueChange = [this] { proc.setRowsPerBeat ((int) rpbSlider.getValue()); refreshPatternControls(); };
    bpbSlider.onValueChange = [this] { proc.setBeatsPerBar ((int) bpbSlider.getValue()); refreshPatternControls(); };
    lenSlider.onValueChange = [this] { proc.setPatternRows ((int) lenSlider.getValue()); refreshPatternControls(); };
    for (auto* l : { &rpbLabel, &bpbLabel, &lenLabel })
    {
        l->setColour (juce::Label::textColourId, C::dimText);
        l->setJustificationType (juce::Justification::centredRight);
    }

    prevPage.onClick = [this] { stepView.follow = false; followButton.setToggleState (false, juce::dontSendNotification); stepView.setPage (stepView.getPage() - 1); };
    nextPage.onClick = [this] { stepView.follow = false; followButton.setToggleState (false, juce::dontSendNotification); stepView.setPage (stepView.getPage() + 1); };
    followButton.setToggleState (true, juce::dontSendNotification);
    followButton.setTooltip ("Turn the page with the playhead");
    followButton.onClick = [this] { stepView.follow = followButton.getToggleState(); };
    stepView.onPageChanged = [this] { updatePageLabel(); };

    for (int b : { 1, 2, 4, 8, 16 }) zoomBox.addItem ("Show " + juce::String (b) + (b == 1 ? " bar" : " bars"), b);
    zoomBox.setSelectedId (proc.barsVisible, juce::dontSendNotification);
    zoomBox.setTooltip ("How many bars fit on screen");
    zoomBox.onChange = [this]
    {
        // keep the bar that's currently first on screen in view
        const int firstBar = stepView.getPage() * proc.barsVisible;
        proc.barsVisible = juce::jmax (1, zoomBox.getSelectedId());
        stepView.setPage (firstBar / proc.barsVisible);
        refreshPatternControls();
    };

    kitButton.setTooltip ("Pick a folder of drum samples; files are matched to lanes by name (kick, snare, hat...)");
    kitButton.onClick = [this]
    {
        chooser = std::make_unique<juce::FileChooser> ("Choose a folder of drum samples", defaultSampleFolder());
        juce::Component::SafePointer<PIGTrackerAudioProcessorEditor> safe (this);
        chooser->launchAsync (juce::FileBrowserComponent::openMode | juce::FileBrowserComponent::canSelectDirectories,
                              [safe] (const juce::FileChooser& fc)
        {
            if (safe == nullptr || fc.getResult() == juce::File()) return;
            safe->statusLabel.setText (safe->proc.loadKitFolder (fc.getResult()), juce::dontSendNotification);
            for (auto* s : safe->strips) s->refresh();
        });
    };

    for (auto* c : std::initializer_list<juce::Component*> { &playButton, &syncButton, &bpmSlider, &bpmLabel, &posLabel,
                                                             &masterSlider, &rpbSlider, &bpbSlider, &lenSlider, &rpbLabel,
                                                             &bpbLabel, &lenLabel, &prevPage, &nextPage, &pageLabel,
                                                             &followButton, &zoomBox, &kitButton, &statusLabel, &stepView })
        addAndMakeVisible (c);

    for (int l = 0; l < proc.numLanes(); ++l)
        addAndMakeVisible (strips.add (new LaneStrip (proc, l)));

    refreshPatternControls();
    seenVersion = proc.songVersion.load();

    setResizable (true, true);
    setResizeLimits (900, 380, 2600, 1400);
    setSize (1180, 480);
    startTimerHz (15);
}

PIGTrackerAudioProcessorEditor::~PIGTrackerAudioProcessorEditor()
{
    setLookAndFeel (nullptr);
}

void PIGTrackerAudioProcessorEditor::refreshPatternControls()
{
    const auto& pat = proc.pattern();
    rpbSlider.setValue (pat.rowsPerBeat, juce::dontSendNotification);
    bpbSlider.setValue (pat.beatsPerBar, juce::dontSendNotification);
    lenSlider.setValue (pat.rows, juce::dontSendNotification);
    stepView.setPage (stepView.getPage());   // clamp to the new page count
    updatePageLabel();
    stepView.repaint();
}

void PIGTrackerAudioProcessorEditor::updatePageLabel()
{
    const auto& pat = proc.pattern();
    const int totalBars = (pat.rows + pat.rowsPerBar() - 1) / pat.rowsPerBar();
    const int first = stepView.getPage() * proc.barsVisible + 1;
    const int last  = juce::jmin (totalBars, first + proc.barsVisible - 1);
    pageLabel.setText ((first == last ? "Bar " + juce::String (first) : "Bars " + juce::String (first) + "-" + juce::String (last))
                           + "/" + juce::String (totalBars),
                       juce::dontSendNotification);
    prevPage.setEnabled (stepView.numPages() > 1);
    nextPage.setEnabled (stepView.numPages() > 1);
}

void PIGTrackerAudioProcessorEditor::timerCallback()
{
    const bool sync = syncButton.getToggleState();
    playButton.setEnabled (! sync);
    bpmSlider.setEnabled (! sync);
    bpmLabel.setText (sync ? "Host " + juce::String (proc.shownBpm.load(), 1) + " BPM" : juce::String(),
                      juce::dontSendNotification);

    const int row = proc.playRow.load();
    const auto& pat = proc.pattern();
    posLabel.setText (row < 0 ? "Stopped"
                              : "Row " + juce::String (row).paddedLeft ('0', 2) + "/" + juce::String (pat.rows)
                                  + "  Bar " + juce::String (row / pat.rowsPerBar() + 1)
                                  + " Beat " + juce::String ((row % pat.rowsPerBar()) / pat.rowsPerBeat + 1),
                      juce::dontSendNotification);

    if (const auto v = proc.songVersion.load(); v != seenVersion)
    {
        seenVersion = v;
        zoomBox.setSelectedId (proc.barsVisible, juce::dontSendNotification);
        for (auto* s : strips) s->refresh();
        refreshPatternControls();
    }
}

void PIGTrackerAudioProcessorEditor::paint (juce::Graphics& g)
{
    g.fillAll (C::background);
    g.setColour (C::panel);
    g.fillRect (getLocalBounds().removeFromTop (kTopH));

    // Little column captions above the lane knobs.
    g.setColour (C::dimText);
    g.setFont (juce::FontOptions (11.0f));
    juce::Rectangle<int> cap (0, kTopH + 4, kStripW - 4, StepView::kHeader);
    const int k = strips.isEmpty() ? 38 : strips[0]->getHeight() + 2;
    juce::ignoreUnused (k);
    auto c = cap;
    for (auto* t : { "Vel", "Pan", "Vol" })
        g.drawText (t, c.removeFromRight (juce::jmin (38, strips.isEmpty() ? 38 : strips[0]->getHeight() + 2)),
                    juce::Justification::centred);
    g.drawText ("Sample", cap.withTrimmedLeft (12), juce::Justification::centredLeft);
}

void PIGTrackerAudioProcessorEditor::resized()
{
    auto r = getLocalBounds();
    auto top = r.removeFromTop (kTopH).reduced (8, 6);

    auto row1 = top.removeFromTop (30);
    playButton.setBounds (row1.removeFromLeft (70).reduced (0, 2));
    row1.removeFromLeft (8);
    syncButton.setBounds (row1.removeFromLeft (120));
    bpmSlider.setBounds (row1.removeFromLeft (130).reduced (0, 3));
    row1.removeFromLeft (8);
    bpmLabel.setBounds (row1.removeFromLeft (140));
    posLabel.setBounds (row1.removeFromLeft (300));
    masterSlider.setBounds (row1.removeFromRight (130).reduced (0, 3));

    top.removeFromTop (4);
    auto row2 = top.removeFromTop (30);
    rpbLabel.setBounds (row2.removeFromLeft (70));
    rpbSlider.setBounds (row2.removeFromLeft (90).reduced (0, 2));
    bpbLabel.setBounds (row2.removeFromLeft (75));
    bpbSlider.setBounds (row2.removeFromLeft (90).reduced (0, 2));
    lenLabel.setBounds (row2.removeFromLeft (60));
    lenSlider.setBounds (row2.removeFromLeft (100).reduced (0, 2));
    row2.removeFromLeft (16);
    prevPage.setBounds (row2.removeFromLeft (30).reduced (0, 2));
    pageLabel.setBounds (row2.removeFromLeft (110));
    nextPage.setBounds (row2.removeFromLeft (30).reduced (0, 2));
    row2.removeFromLeft (8);
    followButton.setBounds (row2.removeFromLeft (75));
    zoomBox.setBounds (row2.removeFromLeft (110).reduced (0, 3));
    kitButton.setBounds (row2.removeFromRight (140).reduced (0, 2));
    statusLabel.setBounds (row2.reduced (8, 0));

    r.reduce (0, 4);
    auto left = r.removeFromLeft (kStripW);
    stepView.setBounds (r.withTrimmedRight (6));

    left.removeFromTop (StepView::kHeader);
    const float lh = stepView.laneHeight();
    for (int i = 0; i < strips.size(); ++i)
        strips[i]->setBounds (left.getX(), left.getY() + (int) std::round (i * lh),
                              left.getWidth() - 4, (int) std::round ((i + 1) * lh) - (int) std::round (i * lh));
}
