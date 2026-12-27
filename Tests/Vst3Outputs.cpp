// Opens the installed VST3 the way a DAW does and lists its outputs. Build and run: Tests/run_vst3_outputs.sh [path to the .vst3]
#include <CoreFoundation/CoreFoundation.h>
#include <pluginterfaces/base/ipluginbase.h>
#include <pluginterfaces/vst/ivstcomponent.h>
#include <pluginterfaces/vst/ivstaudioprocessor.h>
#include <pluginterfaces/vst/ivstprocesscontext.h>
#include <iostream>
#include <string>
#include <vector>
#include <cstring>
#include <cmath>
using namespace Steinberg;

static int failures = 0;
static void check (bool ok, const std::string& what) { std::cout << (ok ? "PASS  " : "FAIL  ") << what << std::endl; if (! ok) ++failures; }

int main (int, char** argv)
{
    auto url = CFURLCreateFromFileSystemRepresentation (nullptr, (const UInt8*) argv[1], (CFIndex) std::strlen (argv[1]), true);
    auto bundle = CFBundleCreate (nullptr, url);
    if (bundle == nullptr || ! CFBundleLoadExecutable (bundle)) { std::cout << "FAIL  can't load it\n"; return 1; }
    auto entry   = (bool (*) (CFBundleRef)) CFBundleGetFunctionPointerForName (bundle, CFSTR ("bundleEntry"));
    auto factoryOf = (IPluginFactory* (*)()) CFBundleGetFunctionPointerForName (bundle, CFSTR ("GetPluginFactory"));
    if (entry == nullptr || factoryOf == nullptr || ! entry (bundle)) { std::cout << "FAIL  not a VST3\n"; return 1; }
    auto* factory = factoryOf(); Vst::IComponent* comp = nullptr;
    for (int i = 0; i < factory->countClasses() && comp == nullptr; ++i)
    {
        PClassInfo info; factory->getClassInfo (i, &info);
        if (std::strcmp (info.category, kVstAudioEffectClass) == 0) factory->createInstance (info.cid, Vst::IComponent_iid, (void**) &comp);
    }
    check (comp != nullptr && comp->initialize (nullptr) == kResultOk, "it opens");
    if (comp == nullptr) return 1;

    const int n = comp->getBusCount (Vst::kAudio, Vst::kOutput); bool names = true, stereo = true, on = true;
    for (int i = 0; i < n; ++i)
    {
        Vst::BusInfo b {}; comp->getBusInfo (Vst::kAudio, Vst::kOutput, i, b); std::string s; for (int k = 0; k < 128 && b.name[k] != 0; ++k) s += (char) b.name[k];
        std::cout << "      " << s << ": " << b.channelCount << " channels, " << ((b.flags & Vst::BusInfo::kDefaultActive) ? "on" : "off") << (b.busType == Vst::kMain ? ", main" : "") << "\n";
        names = names && s == (i == 0 ? "Output" : "Out " + std::to_string (i)); stereo = stereo && b.channelCount == 2; on = on && (b.flags & Vst::BusInfo::kDefaultActive);
    }
    check (n == 9 && names && stereo, "a DAW sees Main and eight named stereo outputs");
    check (on, "they are on from the start");

    Vst::IAudioProcessor* proc = nullptr; comp->queryInterface (Vst::IAudioProcessor_iid, (void**) &proc);
    std::vector<Vst::SpeakerArrangement> a ((size_t) n, Vst::SpeakerArr::kStereo);
    check (proc != nullptr && proc->setBusArrangements (nullptr, 0, a.data(), n) == kResultTrue, "nine times stereo is accepted");
    if (proc == nullptr) return 1;
    for (int i = 0; i < n; ++i) comp->activateBus (Vst::kAudio, Vst::kOutput, i, true);
    Vst::ProcessSetup setup { Vst::kRealtime, Vst::kSample32, 512, 48000.0 };
    check (proc->setupProcessing (setup) == kResultOk && comp->setActive (true) == kResultOk, "it starts");
    proc->setProcessing (true);

    // The host plays from the top: the default beat must arrive on Main only
    std::vector<std::vector<float>> data ((size_t) n * 2, std::vector<float> (512, 0.0f)); std::vector<float*> ptr; for (auto& d : data) ptr.push_back (d.data());
    std::vector<Vst::AudioBusBuffers> bus ((size_t) n); for (int i = 0; i < n; ++i) { bus[(size_t) i].numChannels = 2; bus[(size_t) i].channelBuffers32 = ptr.data() + i * 2; }
    std::vector<float> top ((size_t) n, 0.0f); Vst::ProcessContext ctx {}; bool ok = true;
    ctx.state = Vst::ProcessContext::kPlaying | Vst::ProcessContext::kTempoValid | Vst::ProcessContext::kProjectTimeMusicValid; ctx.sampleRate = 48000; ctx.tempo = 120;
    for (int block = 0; block < 200; ++block)
    {
        ctx.projectTimeSamples = block * 512; ctx.projectTimeMusic = block * 512 * 2.0 / 48000.0;
        Vst::ProcessData d; d.processMode = Vst::kRealtime; d.symbolicSampleSize = Vst::kSample32; d.numSamples = 512; d.numOutputs = n; d.outputs = bus.data(); d.processContext = &ctx;
        ok = ok && proc->process (d) == kResultOk;
        for (int i = 0; i < n; ++i) for (int c = 0; c < 2; ++c) for (float v : data[(size_t) (i * 2 + c)]) top[(size_t) i] = std::max (top[(size_t) i], std::abs (v));
    }
    bool rest = true; for (int i = 1; i < n; ++i) rest = rest && top[(size_t) i] == 0.0f;
    check (ok && top[0] > 0.05f && rest, "a new one plays its beat on Main, the others are silent");
    proc->setProcessing (false); comp->setActive (false); comp->terminate();
    std::cout << (failures == 0 ? "ALL PASSED" : "FAILED") << std::endl;
    std::_Exit (failures);
}
