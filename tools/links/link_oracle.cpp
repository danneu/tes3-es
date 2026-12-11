// The engine's own topic matcher behind a pipe (plan/261113-1855/D1).
//
// Built with OpenMW's keywordsearch.cpp, translation.cpp and the files and
// encoding sources its loader reads through, unmodified, by
// tools/links/link_oracle.py. Nothing of the matcher lives here: this file
// only reads requests, calls the engine and prints what it answers.
//
// Requests on stdin, each a header line and then the bytes it counts:
//   L <n> <m>    a data directory and a content file name: the engine loads
//                that content file's .cel, .top and .mrk from the directory,
//                as Engine::prepareEngine does for each content file
//   K <n>        a Dialogue record id; seeded as
//                DialogueManager::getKeywordSearch seeds it
//   F <n> <m>    a phrase form and its topic id (a .top row)
//   T <n>        a text to match
//   C 0          clear the keyword search, as the dialogue window does
//                before it seeds the topics an actor offers
//                (DialogueWindow::updateTopicsPane); K requests may follow
// Every L comes before the first K, and every F before the first T; a K
// comes before the first T or after a C.
// For each T, on stdout: a line with the number of matches, then per match
// a line `<begin> <end> <explicit> <id length>` (byte offsets) and a line
// with the id's bytes.

#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

#include <apps/openmw/mwdialogue/keywordsearch.hpp>
#include <components/debug/debuglog.hpp>
#include <components/files/collections.hpp>
#include <components/files/conversion.hpp>
#include <components/toutf8/toutf8.hpp>
#include <components/translation/translation.hpp>

// The files and encoding sources log through Debug's Log, whose own source
// pulls in the engine's logging setup. This driver logs nothing.
Debug::Level Log::sMinDebugLevel = Debug::Error;
bool Log::sWriteLevel = false;

Log::Log(Debug::Level)
    : mShouldLog(false)
{
}

Log::~Log() {}

Log& Log::operator<<(const std::filesystem::path&)
{
    return *this;
}

Log& Log::operator<<(const std::u8string&)
{
    return *this;
}

Log& Log::operator<<(std::u8string_view)
{
    return *this;
}

Log& Log::operator<<(const char8_t*)
{
    return *this;
}

namespace
{
    [[noreturn]] void malformed(const std::string& header)
    {
        std::cerr << "link-oracle: malformed request: " << header << "\n";
        std::exit(2);
    }

    std::string readBytes(std::istream& in, std::size_t size, const std::string& header)
    {
        std::string bytes(size, '\0');
        in.read(bytes.data(), static_cast<std::streamsize>(size));
        if (static_cast<std::size_t>(in.gcount()) != size || in.get() != '\n')
            malformed(header);
        return bytes;
    }
}

int main()
{
    std::ios::sync_with_stdio(false);
    // The game's encoding (the project's plugins and companion files are
    // Windows-1252), which the loader reads each file through.
    ToUTF8::Utf8Encoder encoder(ToUTF8::WINDOWS_1252);
    Translation::Storage storage;
    storage.setEncoder(&encoder);
    MWDialogue::KeywordSearch search;
    bool seeding = false;
    bool matching = false;

    std::string header;
    while (std::getline(std::cin, header))
    {
        std::istringstream fields(header);
        char kind = 0;
        std::size_t first = 0;
        if (!(fields >> kind >> first))
            malformed(header);
        if (kind == 'L' && !seeding && !matching)
        {
            std::size_t second = 0;
            if (!(fields >> second))
                malformed(header);
            const std::string both = readBytes(std::cin, first + second, header);
            const Files::Collections collections(
                Files::PathContainer{ Files::pathFromUnicodeString(std::string_view(both).substr(0, first)) });
            storage.loadTranslationData(collections, std::string_view(both).substr(first));
        }
        else if (kind == 'K' && !matching)
        {
            seeding = true;
            const std::string id = readBytes(std::cin, first, header);
            search.seed(storage.topicKeyword(id), id);
        }
        else if (kind == 'F' && !matching)
        {
            seeding = true;
            std::size_t second = 0;
            if (!(fields >> second))
                malformed(header);
            const std::string both = readBytes(std::cin, first + second, header);
            storage.addPhraseForm(std::string_view(both).substr(0, first), std::string_view(both).substr(first));
        }
        else if (kind == 'C' && first == 0)
        {
            seeding = true;
            matching = false;
            search.clear();
        }
        else if (kind == 'T')
        {
            matching = true;
            const std::string text = readBytes(std::cin, first, header);
            const std::vector<MWDialogue::KeywordSearch::Match> matches = search.parseHyperText(text, storage);
            std::cout << matches.size() << "\n";
            for (const MWDialogue::KeywordSearch::Match& match : matches)
            {
                std::cout << (match.mBeg - text.begin()) << " " << (match.mEnd - text.begin()) << " "
                          << (match.mExplicit ? 1 : 0) << " " << match.mTopicId.size() << "\n"
                          << match.mTopicId << "\n";
            }
        }
        else
            malformed(header);
    }
    std::cout.flush();
    return 0;
}
