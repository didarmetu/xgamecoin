// Copyright (c) 2012 The Bitcoin developers
// Distributed under the MIT/X11 software license.

#include <string>
#include "version.h"

const std::string CLIENT_NAME("XGamecoin");

#define SOFTWARE_VERSION \\
    "v" STRINGIZE(CLIENT_VERSION_MAJOR) "." \\
    STRINGIZE(CLIENT_VERSION_MINOR) "." \\
    STRINGIZE(CLIENT_VERSION_REVISION)

#ifdef HAVE_BUILD_INFO
#include "build.h"
#endif

#ifndef BUILD_DESC
#define BUILD_DESC SOFTWARE_VERSION "-dev"
#endif

#ifndef BUILD_DATE
#define BUILD_DATE __DATE__ ", " __TIME__
#endif

const std::string CLIENT_BUILD(BUILD_DESC);
const std::string CLIENT_DATE(BUILD_DATE);
