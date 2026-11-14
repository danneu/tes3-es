// The engine's own topic matcher behind a pipe (plan/261113-1855/D1).
//
// Built with OpenMW's keywordsearch.cpp and translation.cpp, unmodified, by
// tools/links/link_oracle.py. Nothing of the matcher lives here: this file
// only reads requests, calls the engine and prints what it answers.
//
// Requests on stdin, each a header line and then the bytes it counts:
//   K <n>        a Dialogue record id; seeded as
//                DialogueManager::getKeywordSearch seeds it
//   F <n> <m>    a phrase form and its topic id (a .top row)
//   T <n>        a text to match
// Every K and F comes before the first T. For each T, on stdout: a line with
// the number of matches, then per match a line `<begin> <end> <explicit>
// <id length>` (byte offsets) and a line with the id's bytes.

#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <sstream>
#include <string>
#include <string_view>
#include <vector>

#include <apps/openmw/mwdialogue/keywordsearch.hpp>
#include <components/translation/translation.hpp>

// translation.cpp also holds the loader of .top and .mrk files, which this
// driver never calls: forms arrive by addPhraseForm. The loader's own
// dependencies are satisfied here so the engine file links as it is.
namespace
{
    [[noreturn]] void neverCalled(const char* name)
    {
        std::cerr << "link-oracle: the engine called " << name << ", which this driver does not provide\n";
        std::abort();
    }
}

namespace ToUTF8
{
    std::string_view Utf8Encoder::getUtf8(std::string_view)
    {
        neverCalled("ToUTF8::Utf8Encoder::getUtf8");
    }
}

namespace Files
{
    const MultiDirCollection& Collections::getCollection(std::string_view) const
    {
        neverCalled("Files::Collections::getCollection");
    }

    std::filesystem::path MultiDirCollection::getPath(std::string_view) const
    {
        neverCalled("Files::MultiDirCollection::getPath");
    }

    bool MultiDirCollection::doesExist(std::string_view) const
    {
        neverCalled("Files::MultiDirCollection::doesExist");
    }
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
    Translation::Storage storage;
    MWDialogue::KeywordSearch search;
    bool matching = false;

    std::string header;
    while (std::getline(std::cin, header))
    {
        std::istringstream fields(header);
        char kind = 0;
        std::size_t first = 0;
        if (!(fields >> kind >> first))
            malformed(header);
        if (kind == 'K' && !matching)
        {
            const std::string id = readBytes(std::cin, first, header);
            search.seed(storage.topicKeyword(id), id);
        }
        else if (kind == 'F' && !matching)
        {
            std::size_t second = 0;
            if (!(fields >> second))
                malformed(header);
            const std::string both = readBytes(std::cin, first + second, header);
            storage.addPhraseForm(std::string_view(both).substr(0, first), std::string_view(both).substr(first));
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
