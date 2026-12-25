#pragma once

// Reads Impulse Tracker (.it) songs: samples, instruments and patterns.
// Standard library only, so it can be tested alone (Tests/run_it_test.sh).
// Written from the public format description (ITTECH) and research/recipe/itsample.py.
//
// Damaged files are expected. Every read is checked against the end of the file, and
// the total amount of audio is capped. A file that can't be used at all gives an
// error; a damaged part is left empty or cut short, and says so in plain words.
//
// It allocates and takes its time: never call it on the audio thread.

#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <string>
#include <utility>
#include <vector>

namespace pt
{
namespace it
{
constexpr int kChannels    = 64;
constexpr int kMaxRows     = 200;
constexpr int kNotes       = 120;   // 0 = C-0 .. 119 = B-9
constexpr int kMiddleC     = 60;    // C-5: a sample plays at its own rate
constexpr int kNoteCut     = 254;
constexpr int kNoteOff     = 255;
constexpr int kOrderSkip   = 254;   // "+++"
constexpr int kOrderEnd    = 255;   // "---"
constexpr int kMaxPatterns = 256;   // an order is one byte, so no more can be played
constexpr int kMaxHeaders  = 4000;  // samples or instruments (IT itself stops at 99)

struct Cell
{
    int16_t note       = -1;   // -1 = empty, 0..119, 254 = cut, 255 = off, anything else = fade
    int16_t volume     = -1;   // -1 = empty, else the volume column as stored (0..64 = volume, above = panning and effects)
    uint8_t instrument = 0;    // 0 = none (in sample mode: the sample number)
    uint8_t effect     = 0;    // 0 = none, 1 = A .. 26 = Z
    uint8_t param      = 0;

    bool hasNote() const noexcept { return note >= 0 && note < kNotes; }
    bool isEmpty() const noexcept { return note < 0 && volume < 0 && instrument == 0 && effect == 0 && param == 0; }
};

struct Pattern
{
    int rows = 64;
    std::vector<Cell> cells = std::vector<Cell> (64 * (size_t) kChannels);   // row by row, 64 channels each

    const Cell& at (int row, int channel) const { return cells[(size_t) row * (size_t) kChannels + (size_t) channel]; }
    Cell&       at (int row, int channel)       { return cells[(size_t) row * (size_t) kChannels + (size_t) channel]; }
};

struct Loop
{
    bool on = false, pingPong = false;
    uint32_t start = 0, end = 0;   // end = the first value after the loop
};

struct Sample
{
    std::string name, fileName;    // UTF-8
    uint32_t length = 0;           // per channel, as the file says; frames() is what could be read
    bool wide = false;             // 16 bit, else 8
    bool stereo = false, packed = false;
    bool isSigned = true, delta = false, bigEndian = false;   // how it is stored; the audio below is already converted
    Loop loop, sustainLoop;        // always inside the audio
    uint32_t rate = 8363;          // values per second at C-5
    int volume = 64;               // default volume, 0..64
    int globalVolume = 64;         // 0..64
    std::vector<std::vector<float>> audio;   // one per channel, -1..1; no channels = no audio
    std::string problem;           // empty = fine, else what is wrong with it

    int  frames() const noexcept   { return audio.empty() ? 0 : (int) audio[0].size(); }
    bool hasAudio() const noexcept { return frames() > 0; }
};

struct Key { uint8_t note = 0, sample = 0; };   // sample 0 = silent

struct Instrument
{
    std::string name, fileName;
    std::array<Key, kNotes> keys {};   // what each pattern note plays
};

struct Song
{
    std::string title;
    uint16_t flags = 0;
    int speed = 6;                     // ticks per row
    int tempo = 125;
    int rowsPerBeat = 0, rowsPerBar = 0;   // row highlights; 0 = the file doesn't say
    std::vector<uint8_t> orders;       // pattern numbers, 254 = skip, 255 = end
    std::vector<Sample> samples;       // number 1 is samples[0]
    std::vector<Instrument> instruments;   // number 1 is instruments[0]; empty in sample mode
    std::vector<Pattern> patterns;     // number 0 is patterns[0]
    std::vector<std::string> warnings; // damaged parts outside the samples

    bool instrumentMode() const noexcept { return (flags & 4) != 0; }
    bool linearSlides() const noexcept   { return (flags & 8) != 0; }
};

struct Result
{
    Song song;
    std::string error;   // empty = it worked
    bool ok() const noexcept { return error.empty(); }
};

// Which sample a pattern note plays, and at which note. sample 0 = nothing sounds.
inline Key played (const Song& s, int note, int instrument) noexcept
{
    Key k;
    if (note < 0 || note >= kNotes || instrument <= 0) return k;
    if (s.instrumentMode())
    {
        if ((size_t) instrument > s.instruments.size()) return k;
        k = s.instruments[(size_t) instrument - 1].keys[(size_t) note];
    }
    else if (instrument <= 255) { k.note = (uint8_t) note; k.sample = (uint8_t) instrument; }
    if (k.sample > s.samples.size() || k.note >= kNotes) return {};
    return k;
}

// Values per second when the sample sounds at this note.
inline double rateAt (const Sample& s, int note) noexcept { return s.rate * std::pow (2.0, (note - kMiddleC) / 12.0); }

struct Usage
{
    int note     = kMiddleC;   // the note it sounds at most often (C-5 if the song never plays it)
    double rate  = 8363.0;     // values per second at that note
    int noteHits = 0;          // how often at that note
    int hits     = 0;          // how often at any note
};

// How the song plays each sample; usage (song)[0] is sample 1. Like itsample.py, it counts
// every stored pattern once, however often the order list plays it. A note without an
// instrument goes to the channel's last one in that pattern. Slides to a note count too.
// If two notes come out even, the one that comes first in the song wins.
inline std::vector<Usage> usage (const Song& s)
{
    struct Count { int hits = 0, first = 0; };
    std::vector<std::array<Count, kNotes>> counts (s.samples.size());
    int order = 0;
    for (const auto& p : s.patterns)
    {
        std::array<int, kChannels> last {};
        for (int r = 0; r < p.rows; ++r)
            for (int ch = 0; ch < kChannels; ++ch)
            {
                const auto& c = p.at (r, ch);
                if (c.instrument != 0) last[(size_t) ch] = c.instrument;
                if (! c.hasNote()) continue;
                const auto k = played (s, c.note, last[(size_t) ch]);
                if (k.sample == 0) continue;
                auto& n = counts[(size_t) k.sample - 1][k.note];
                if (n.hits++ == 0) n.first = order;
                ++order;
            }
    }
    std::vector<Usage> out (s.samples.size());
    for (size_t i = 0; i < out.size(); ++i)
    {
        auto& u = out[i];
        int first = 0;
        for (int n = 0; n < kNotes; ++n)
        {
            const auto& c = counts[i][(size_t) n];
            u.hits += c.hits;
            if (c.hits > u.noteHits || (c.hits > 0 && c.hits == u.noteHits && c.first < first)) { u.note = n; u.noteHits = c.hits; first = c.first; }
        }
        u.rate = rateAt (s.samples[i], u.note);
    }
    return out;
}

//==============================================================================
namespace detail
{
// The file's bytes. Anything past the end reads as 0; has() says whether it is there.
struct Bytes
{
    const uint8_t* data = nullptr;
    size_t size = 0;

    bool   has (size_t at, size_t n) const noexcept { return at <= size && n <= size - at; }
    size_t left (size_t at) const noexcept          { return at < size ? size - at : 0; }
    uint8_t  u8  (size_t at) const noexcept { return at < size ? data[at] : (uint8_t) 0; }
    uint16_t u16 (size_t at) const noexcept { return (uint16_t) (u8 (at) | (u8 (at + 1) << 8)); }
    uint32_t u32 (size_t at) const noexcept { return u16 (at) | ((uint32_t) u16 (at + 2) << 16); }
    bool is (size_t at, const char* four) const noexcept { return has (at, 4) && std::memcmp (data + at, four, 4) == 0; }

    // A name: DOS letters (code page 437) up to the first 0, as UTF-8 without spaces around it.
    std::string text (size_t at, size_t n) const
    {
        static const uint16_t high[128] = {
            0x00c7, 0x00fc, 0x00e9, 0x00e2, 0x00e4, 0x00e0, 0x00e5, 0x00e7, 0x00ea, 0x00eb, 0x00e8, 0x00ef, 0x00ee, 0x00ec, 0x00c4, 0x00c5,
            0x00c9, 0x00e6, 0x00c6, 0x00f4, 0x00f6, 0x00f2, 0x00fb, 0x00f9, 0x00ff, 0x00d6, 0x00dc, 0x00a2, 0x00a3, 0x00a5, 0x20a7, 0x0192,
            0x00e1, 0x00ed, 0x00f3, 0x00fa, 0x00f1, 0x00d1, 0x00aa, 0x00ba, 0x00bf, 0x2310, 0x00ac, 0x00bd, 0x00bc, 0x00a1, 0x00ab, 0x00bb,
            0x2591, 0x2592, 0x2593, 0x2502, 0x2524, 0x2561, 0x2562, 0x2556, 0x2555, 0x2563, 0x2551, 0x2557, 0x255d, 0x255c, 0x255b, 0x2510,
            0x2514, 0x2534, 0x252c, 0x251c, 0x2500, 0x253c, 0x255e, 0x255f, 0x255a, 0x2554, 0x2569, 0x2566, 0x2560, 0x2550, 0x256c, 0x2567,
            0x2568, 0x2564, 0x2565, 0x2559, 0x2558, 0x2552, 0x2553, 0x256b, 0x256a, 0x2518, 0x250c, 0x2588, 0x2584, 0x258c, 0x2590, 0x2580,
            0x03b1, 0x00df, 0x0393, 0x03c0, 0x03a3, 0x03c3, 0x00b5, 0x03c4, 0x03a6, 0x0398, 0x03a9, 0x03b4, 0x221e, 0x03c6, 0x03b5, 0x2229,
            0x2261, 0x00b1, 0x2265, 0x2264, 0x2320, 0x2321, 0x00f7, 0x2248, 0x00b0, 0x2219, 0x00b7, 0x221a, 0x207f, 0x00b2, 0x25a0, 0x00a0 };
        std::string s;
        for (size_t i = 0; i < n; ++i)
        {
            const uint8_t c = u8 (at + i);
            if (c == 0) break;
            if (c < 128) { s += c < 32 || c == 127 ? ' ' : (char) c; continue; }
            const int u = high[c - 128];
            if (u < 0x800) s += (char) (0xc0 | (u >> 6));
            else         { s += (char) (0xe0 | (u >> 12)); s += (char) (0x80 | ((u >> 6) & 63)); }
            s += (char) (0x80 | (u & 63));
        }
        const auto a = s.find_first_not_of (' ');
        return a == std::string::npos ? std::string() : s.substr (a, s.find_last_not_of (' ') - a + 1);
    }
};

// Numbers of 1 to 17 bits, lowest bit first. Past the end it gives zeros and keeps counting.
struct Bits
{
    const uint8_t* data;
    size_t size, pos = 0;

    uint32_t take (int n) noexcept
    {
        uint32_t v = 0;
        for (int got = 0; got < n;)
        {
            const size_t byte = pos >> 3;
            const int shift = (int) (pos & 7), now = std::min (8 - shift, n - got);
            if (byte < size) v |= (((uint32_t) data[byte] >> shift) & ((1u << now) - 1u)) << got;
            got += now; pos += (size_t) now;
        }
        return v;
    }
    bool ranOut() const noexcept { return pos > size * 8 + 32; }   // a little slack at the end, as itsample.py has it
};

// IT's own compression: blocks of 32 KB, each a run of differences whose width in bits
// changes on the way. IT 2.15 stores differences of differences. Reads one channel from
// `at` on and moves `at` behind it. false = the data broke off or makes no sense; what
// came before that is kept.
inline bool unpack (const Bytes& f, size_t& at, size_t count, bool wide, bool twice, size_t& budget, std::vector<float>& out)
{
    const int top = wide ? 17 : 9, half = wide ? 8 : 4;
    const uint32_t mask = wide ? 0xffffu : 0xffu;
    const size_t perBlock = wide ? 0x4000 : 0x8000;
    const float scale = wide ? 1.0f / 32768.0f : 1.0f / 128.0f;

    while (out.size() < count)
    {
        if (! f.has (at, 2)) return false;
        const size_t said = f.u16 (at), size = std::min (said, f.left (at + 2));
        const size_t n = std::min (perBlock, count - out.size());
        if (n + size > budget) return false;
        budget -= n + size;

        Bits bits { f.data + at + 2, size };
        at += 2 + size;
        int w = top;
        uint32_t a = 0, b = 0;
        for (size_t k = 0; k < n;)
        {
            uint32_t v = bits.take (w);
            if (bits.ranOut()) return false;
            int next = 0;   // not 0: this number was a new width
            if (w < 7)
            {
                if (v == 1u << (w - 1)) next = (int) bits.take (wide ? 4 : 3) + 1;
            }
            else if (w < top)
            {
                const uint32_t edge = (mask >> (top - w)) - (uint32_t) half;
                if (v > edge && v <= edge + 2u * (uint32_t) half) next = (int) (v - edge);
            }
            else if (v & (1u << (top - 1)))
            {
                w = (int) ((v + 1) & 0xff);
                if (w == 0 || w > top) return false;
                continue;
            }
            if (next != 0) { w = next < w ? next : next + 1; continue; }

            if (w < top - 1 && (v & (1u << (w - 1)))) v -= 1u << w;   // negative
            a = (a + v) & mask;
            b = (b + a) & mask;
            const int value = (int) (twice ? b : a);
            out.push_back ((float) (value > (int) (mask >> 1) ? value - (int) mask - 1 : value) * scale);
            ++k;
        }
    }
    return true;
}

// One channel of a plain sample. Reads `count` values, which must be in the file.
inline void plain (const Bytes& f, size_t at, size_t count, const Sample& s, std::vector<float>& out)
{
    out.resize (count);
    const uint32_t flip = s.isSigned ? 0u : s.wide ? 0x8000u : 0x80u;
    uint32_t sum = 0;
    for (size_t i = 0; i < count; ++i)
    {
        uint32_t v = 0;
        if (! s.wide)         v = f.u8 (at + i);
        else if (s.bigEndian) v = ((uint32_t) f.u8 (at + 2 * i) << 8) | f.u8 (at + 2 * i + 1);
        else                  v = f.u16 (at + 2 * i);
        if (s.delta) v = sum = sum + v;
        v ^= flip;
        out[i] = s.wide ? (float) (int16_t) (uint16_t) v / 32768.0f : (float) (int8_t) (uint8_t) v / 128.0f;
    }
}

inline Loop loop (const Bytes& f, size_t at, bool on, bool pingPong, int frames)
{
    Loop l;
    l.start = f.u32 (at);
    l.end = std::min (f.u32 (at + 4), (uint32_t) frames);
    l.on = on && l.start < l.end;
    if (! l.on) l.start = l.end = 0;
    l.pingPong = l.on && pingPong;
    return l;
}

inline void readAudio (const Bytes& f, size_t at, int convert, Sample& s, size_t& budget)
{
    const size_t channels = s.stereo ? 2 : 1, width = s.wide ? 2 : 1;
    if (at == 0 || f.left (at) == 0) { s.problem = "Its audio is missing from the file."; return; }
    if ((convert & ~0x27) != 0)      { s.problem = "Its audio is stored in a way this reader doesn't know."; return; }   // 0x20 only asks IT a question

    const char* const tooMuch = "The file claims more audio than this reader takes.";
    const char* const cutShort = "The file breaks off in the middle of this sample.";
    std::vector<std::vector<float>> audio (channels);
    if (s.packed)
    {
        for (auto& c : audio)
            if (! unpack (f, at, s.length, s.wide, s.delta, budget, c))
            {
                s.problem = "Its packed audio is cut off or damaged from some point on.";
                break;
            }
    }
    else
    {
        // Stereo is all of the left side, then all of the right.
        const size_t bytes = (size_t) s.length * width;
        const size_t first = std::min (bytes, f.left (at)) / width;
        if (first * channels > budget) { s.problem = tooMuch; return; }
        budget -= first * channels;
        plain (f, at, first, s, audio[0]);
        size_t last = first;
        if (s.stereo)
        {
            const size_t from = first < s.length ? f.size : at + bytes;   // a left side cut short leaves nothing for the right
            last = std::min (bytes, f.left (from)) / width;
            plain (f, from, last, s, audio[1]);
        }
        if (last < s.length) s.problem = cutShort;
    }
    for (auto& c : audio) c.resize (audio[0].size(), 0.0f);   // what is missing on the right is silence
    if (! audio[0].empty()) s.audio = std::move (audio);
}

inline Sample readSample (const Bytes& f, size_t at, size_t& budget)
{
    Sample s;
    if (! f.is (at, "IMPS") || ! f.has (at, 0x50)) { s.problem = "Its description is missing from the file."; return s; }
    const int flags = f.u8 (at + 0x12), convert = f.u8 (at + 0x2e);
    s.fileName     = f.text (at + 0x04, 12);
    s.name         = f.text (at + 0x14, 26);
    s.globalVolume = std::min (64, (int) f.u8 (at + 0x11));
    s.volume       = std::min (64, (int) f.u8 (at + 0x13));
    s.wide         = (flags & 2) != 0;
    s.stereo       = (flags & 4) != 0;
    s.packed       = (flags & 8) != 0;
    s.isSigned     = (convert & 1) != 0;
    s.bigEndian    = (convert & 2) != 0;
    s.delta        = (convert & 4) != 0;
    if (const auto r = f.u32 (at + 0x3c)) s.rate = r;
    if ((flags & 1) != 0) s.length = f.u32 (at + 0x30);
    if (s.length > 0) readAudio (f, f.u32 (at + 0x48), convert, s, budget);
    s.loop        = loop (f, at + 0x34, (flags & 0x10) != 0, (flags & 0x40) != 0, s.frames());
    s.sustainLoop = loop (f, at + 0x40, (flags & 0x20) != 0, (flags & 0x80) != 0, s.frames());
    return s;
}

// false = damaged; the rows read so far are kept.
inline bool readPattern (const Bytes& f, size_t at, Pattern& p)
{
    if (at == 0) return true;             // an empty pattern of 64 rows
    if (! f.has (at, 8)) return false;
    const int rows = f.u16 (at + 2);
    if (rows == 0) return false;
    p.rows = std::min (rows, kMaxRows);
    p.cells.assign ((size_t) p.rows * (size_t) kChannels, Cell());

    const size_t end = at + 8 + std::min ((size_t) f.u16 (at), f.left (at + 8));
    std::array<uint8_t, kChannels> masks {};
    std::array<Cell, kChannels> last {};
    size_t q = at + 8;
    for (int r = 0; r < p.rows;)
    {
        if (q >= end) return false;
        const int c = f.u8 (q++);
        if (c == 0) { ++r; continue; }
        const int ch = (c - 1) & 63;
        auto& mask = masks[(size_t) ch];
        auto& m = last[(size_t) ch];
        if ((c & 128) != 0) { if (q >= end) return false; mask = f.u8 (q++); }
        const size_t need = (size_t) ((mask & 1) + ((mask >> 1) & 1) + ((mask >> 2) & 1) + ((mask >> 3) & 1) * 2);
        if (end - q < need) return false;
        if ((mask & 1) != 0) m.note = f.u8 (q++);
        if ((mask & 2) != 0) m.instrument = f.u8 (q++);
        if ((mask & 4) != 0) m.volume = f.u8 (q++);
        if ((mask & 8) != 0) { m.effect = f.u8 (q++); m.param = f.u8 (q++); }
        auto& cell = p.at (r, ch);        // 16..128 = the same as last time in this channel
        if ((mask & 0x11) != 0) cell.note = m.note;
        if ((mask & 0x22) != 0) cell.instrument = m.instrument;
        if ((mask & 0x44) != 0) cell.volume = m.volume;
        if ((mask & 0x88) != 0) { cell.effect = m.effect; cell.param = m.param; }
    }
    return rows <= kMaxRows;
}
} // namespace detail

//==============================================================================
// Reads a whole song. The bytes are not needed afterwards.
inline Result read (const uint8_t* data, size_t size)
{
    Result res;
    auto fail = [&res] (const char* why) { res.song = Song(); res.error = why; return std::move (res); };
    const detail::Bytes f { data, data == nullptr ? 0 : size };
    auto& s = res.song;

    if (f.size == 0)          return fail ("The file is empty.");
    if (! f.is (0, "IMPM"))   return fail ("This is not an Impulse Tracker song.");
    if (! f.has (0, 0xc0))    return fail ("The file breaks off before the song starts.");
    const size_t orders = f.u16 (0x20), instruments = f.u16 (0x22), samples = f.u16 (0x24), patterns = f.u16 (0x26);
    if (instruments > (size_t) kMaxHeaders || samples > (size_t) kMaxHeaders)
        return fail ("The file is damaged: it claims to hold thousands of samples or instruments.");
    const size_t insAt = 0xc0 + orders, smpAt = insAt + 4 * instruments, patAt = smpAt + 4 * samples;
    if (! f.has (0, patAt + 4 * patterns)) return fail ("The file breaks off before the song starts.");

    s.title = f.text (4, 26);
    s.flags = f.u16 (0x2c);
    if (const int v = f.u8 (0x32))        s.speed = v;
    if (const int v = f.u8 (0x33); v > 30) s.tempo = v;
    if ((f.u16 (0x2e) & 4) != 0) { s.rowsPerBeat = f.u8 (0x1e); s.rowsPerBar = f.u8 (0x1f); }
    s.orders.assign (data + 0xc0, data + insAt);

    if (s.instrumentMode())
        for (size_t i = 0; i < instruments; ++i)
        {
            Instrument ins;
            const size_t at = f.u32 (insAt + 4 * i);
            if (f.is (at, "IMPI") && f.has (at, 0x40 + 2 * (size_t) kNotes))
            {
                ins.fileName = f.text (at + 0x04, 12);
                ins.name     = f.text (at + 0x20, 26);
                for (size_t k = 0; k < (size_t) kNotes; ++k) ins.keys[k] = { f.u8 (at + 0x40 + 2 * k), f.u8 (at + 0x41 + 2 * k) };
            }
            else s.warnings.push_back ("Instrument " + std::to_string (i + 1) + " is missing from the file.");
            s.instruments.push_back (std::move (ins));
        }

    // Samples may share their audio, so a small file can claim any amount of it. The budget
    // holds every honest file: one value takes a byte, or down to a bit when packed.
    size_t budget = std::max (std::min (size, (size_t) 1 << 22) * 16 + ((size_t) 1 << 20), std::min (size, (size_t) 1 << 29) * 2);
    for (size_t i = 0; i < samples; ++i)
        s.samples.push_back (detail::readSample (f, f.u32 (smpAt + 4 * i), budget));

    for (size_t i = 0; i < std::min (patterns, (size_t) kMaxPatterns); ++i)
    {
        Pattern p;
        if (! detail::readPattern (f, f.u32 (patAt + 4 * i), p)) s.warnings.push_back ("Pattern " + std::to_string (i) + " is damaged.");
        s.patterns.push_back (std::move (p));
    }
    if (patterns > (size_t) kMaxPatterns) s.warnings.push_back ("The file holds more patterns than a song can play; the rest is left out.");
    return res;
}
} // namespace it
} // namespace pt
