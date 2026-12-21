cmake_minimum_required(VERSION 3.20)
project(XGamecoin VERSION 1.1.0 LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(WIN32)
    if(NOT MINGW OR NOT CMAKE_SIZEOF_VOID_P EQUAL 8)
        message(FATAL_ERROR "Windows builds require MinGW-w64 x86_64")
    endif()

    add_compile_definitions(
        WIN32
        _WINDOWS
        WINVER=0x0A00
        _WIN32_WINNT=0x0A00
        __USE_MINGW_ANSI_STDIO=1
        BOOST_THREAD_PROVIDES_GENERIC_SHARED_MUTEX_ON_WIN
    )
endif()

# Detect native string functions before enabling legacy fallbacks.
include(CheckCXXSymbolExists)

check_cxx_symbol_exists(strlcpy "string.h" HAVE_STRLCPY)
check_cxx_symbol_exists(strlcat "string.h" HAVE_STRLCAT)

if(HAVE_STRLCPY)
    add_compile_definitions(HAVE_STRLCPY=1)
endif()

if(HAVE_STRLCAT)
    add_compile_definitions(HAVE_STRLCAT=1)
endif()

find_package(Threads REQUIRED)
find_package(OpenSSL 3 REQUIRED)
find_package(ZLIB REQUIRED)
set(BOOST_ROOT "" CACHE PATH "Boost installation prefix")
find_path(BOOST_HEADERS boost/version.hpp HINTS "${BOOST_ROOT}/include" REQUIRED)
set(BOOST_LIBRARIES "")

# Boost.System is header-only in modern Boost versions.
# Retain the compiled library when available for older installations.
find_library(BOOST_system_LIBRARY
    NAMES boost_system-mt boost_system
    HINTS "${BOOST_ROOT}/lib")

if(BOOST_system_LIBRARY)
    list(APPEND BOOST_LIBRARIES "${BOOST_system_LIBRARY}")
else()
    message(STATUS "Using header-only Boost.System")
endif()

foreach(component filesystem program_options thread chrono)
    find_library(BOOST_${component}_LIBRARY
        NAMES boost_${component}-mt boost_${component}
        HINTS "${BOOST_ROOT}/lib" REQUIRED)
    list(APPEND BOOST_LIBRARIES "${BOOST_${component}_LIBRARY}")
endforeach()

set(BDB_ROOT "" CACHE PATH "Berkeley DB 4.8 installation prefix")
find_path(BDB_INCLUDE_DIR db_cxx.h HINTS "${BDB_ROOT}/include" REQUIRED)
find_library(BDB_LIBRARY NAMES db_cxx-4.8 HINTS "${BDB_ROOT}/lib" REQUIRED)
file(STRINGS "${BDB_INCLUDE_DIR}/db.h" BDB_VERSION_LINES REGEX "^#define[ \t]+DB_VERSION_(MAJOR|MINOR)[ \t]+")
if(NOT BDB_VERSION_LINES MATCHES "DB_VERSION_MAJOR[ \t]+4" OR
   NOT BDB_VERSION_LINES MATCHES "DB_VERSION_MINOR[ \t]+8")
    message(FATAL_ERROR "Berkeley DB 4.8 headers are required for wallet compatibility")
endif()

add_library(xgame_leveldb STATIC
    src/leveldb/db/builder.cc
    src/leveldb/db/c.cc
    src/leveldb/db/db_impl.cc
    src/leveldb/db/db_iter.cc
    src/leveldb/db/dbformat.cc
    src/leveldb/db/filename.cc
    src/leveldb/db/log_reader.cc
    src/leveldb/db/log_writer.cc
    src/leveldb/db/memtable.cc
    src/leveldb/db/repair.cc
    src/leveldb/db/table_cache.cc
    src/leveldb/db/version_edit.cc
    src/leveldb/db/version_set.cc
    src/leveldb/db/write_batch.cc
    src/leveldb/table/block.cc
    src/leveldb/table/block_builder.cc
    src/leveldb/table/filter_block.cc
    src/leveldb/table/format.cc
    src/leveldb/table/iterator.cc
    src/leveldb/table/merger.cc
    src/leveldb/table/table.cc
    src/leveldb/table/table_builder.cc
    src/leveldb/table/two_level_iterator.cc
    src/leveldb/util/arena.cc
    src/leveldb/util/bloom.cc
    src/leveldb/util/cache.cc
    src/leveldb/util/coding.cc
    src/leveldb/util/comparator.cc
    src/leveldb/util/crc32c.cc
    src/leveldb/util/env.cc
    src/leveldb/util/filter_policy.cc
    src/leveldb/util/hash.cc
    src/leveldb/util/histogram.cc
    src/leveldb/util/logging.cc
    src/leveldb/util/options.cc
    src/leveldb/util/status.cc
    src/leveldb/helpers/memenv/memenv.cc
)
target_include_directories(xgame_leveldb PUBLIC src/leveldb/include src/leveldb/helpers PRIVATE src/leveldb)
if(WIN32)
    target_sources(xgame_leveldb PRIVATE
        src/leveldb/util/env_win.cc
        src/leveldb/port/port_win.cc
    )

    target_compile_definitions(xgame_leveldb PRIVATE
        OS_WINDOWS
        LEVELDB_PLATFORM_WINDOWS
        _REENTRANT
    )

    target_compile_options(xgame_leveldb PRIVATE
        -fno-builtin-memcmp)

    target_link_libraries(xgame_leveldb PUBLIC shlwapi)
else()
    target_sources(xgame_leveldb PRIVATE
        src/leveldb/util/env_posix.cc
        src/leveldb/port/port_posix.cc
    )

    target_compile_definitions(xgame_leveldb PRIVATE
        LEVELDB_PLATFORM_POSIX)

    if(APPLE)
        target_compile_definitions(xgame_leveldb PRIVATE OS_MACOSX)
    else()
        target_compile_definitions(xgame_leveldb PRIVATE OS_LINUX)
    endif()
endif()
target_link_libraries(xgame_leveldb PUBLIC Threads::Threads)

add_executable(xgamecoind
    src/alert.cpp
    src/version.cpp
    src/checkpoints.cpp
    src/netbase.cpp
    src/addrman.cpp
    src/crypter.cpp
    src/key.cpp
    src/db.cpp
    src/init.cpp
    src/irc.cpp
    src/keystore.cpp
    src/main.cpp
    src/miner.cpp
    src/net.cpp
    src/protocol.cpp
    src/bitcoinrpc.cpp
    src/rpcdump.cpp
    src/rpcnet.cpp
    src/rpcmining.cpp
    src/rpcwallet.cpp
    src/rpcblockchain.cpp
    src/rpcrawtransaction.cpp
    src/script.cpp
    src/sync.cpp
    src/util.cpp
    src/wallet.cpp
    src/walletdb.cpp
    src/noui.cpp
    src/pbkdf2.cpp
    src/kernel.cpp
    src/scrypt.cpp
    src/zerocoin/Accumulator.cpp
    src/zerocoin/AccumulatorProofOfKnowledge.cpp
    src/zerocoin/Coin.cpp
    src/zerocoin/CoinSpend.cpp
    src/zerocoin/Commitment.cpp
    src/zerocoin/ParamGeneration.cpp
    src/zerocoin/Params.cpp
    src/zerocoin/SerialNumberSignatureOfKnowledge.cpp
    src/zerocoin/SpendMetaData.cpp
    src/zerocoin/ZeroTest.cpp
    src/txdb-leveldb.cpp
)
target_include_directories(xgamecoind PRIVATE src "${BOOST_HEADERS}" "${BDB_INCLUDE_DIR}")
target_compile_definitions(xgamecoind PRIVATE BOOST_SPIRIT_THREADSAFE)
if(APPLE)
    target_compile_definitions(xgamecoind PRIVATE MAC_OSX MSG_NOSIGNAL=0)
endif()
target_link_libraries(xgamecoind PRIVATE xgame_leveldb ${BOOST_LIBRARIES}
    "${BDB_LIBRARY}" OpenSSL::SSL OpenSSL::Crypto ZLIB::ZLIB Threads::Threads ${CMAKE_DL_LIBS})

# Prefer explicitly selected dependency headers over system-wide headers.
set_property(TARGET xgamecoind PROPERTY NO_SYSTEM_FROM_IMPORTED TRUE)
target_include_directories(xgamecoind BEFORE PRIVATE "${OPENSSL_INCLUDE_DIR}")

# Generate current software version and Git build metadata.
add_custom_target(xgame_build_info ALL
    COMMAND "${CMAKE_COMMAND}"
        "-DVERSION=${PROJECT_VERSION}"
        "-DSOURCE_DIR=${CMAKE_SOURCE_DIR}"
        "-DOUTPUT_FILE=${CMAKE_CURRENT_BINARY_DIR}/build.h"
        -P "${CMAKE_SOURCE_DIR}/cmake/GenerateBuildInfo.cmake"
    BYPRODUCTS "${CMAKE_CURRENT_BINARY_DIR}/build.h"
    VERBATIM
)

add_dependencies(xgamecoind xgame_build_info)
target_include_directories(xgamecoind PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
target_compile_definitions(xgamecoind PRIVATE HAVE_BUILD_INFO)


# Automated regression tests.
include(CTest)

if(BUILD_TESTING)
    find_library(BOOST_UNIT_TEST_LIBRARY
        NAMES boost_unit_test_framework-mt boost_unit_test_framework
        HINTS "${BOOST_ROOT}/lib"
        REQUIRED
    )

    get_target_property(XGAME_TEST_SOURCES xgamecoind SOURCES)
    list(REMOVE_ITEM XGAME_TEST_SOURCES src/init.cpp)

    add_executable(xgamecoin_tests
        ${XGAME_TEST_SOURCES}
        src/test/test_bitcoin.cpp
        src/test/Checkpoints_tests.cpp
    )

    target_include_directories(xgamecoin_tests PRIVATE
        src
        "${BOOST_HEADERS}"
        "${BDB_INCLUDE_DIR}"
        "${CMAKE_CURRENT_BINARY_DIR}"
    )

    target_compile_definitions(xgamecoin_tests PRIVATE
        BOOST_SPIRIT_THREADSAFE
        BOOST_TEST_DYN_LINK
        HAVE_BUILD_INFO
    )

    if(APPLE)
        target_compile_definitions(xgamecoin_tests PRIVATE
            MAC_OSX MSG_NOSIGNAL=0)
    endif()

    target_link_libraries(xgamecoin_tests PRIVATE
        xgame_leveldb
        ${BOOST_LIBRARIES}
        "${BOOST_UNIT_TEST_LIBRARY}"
        "${BDB_LIBRARY}"
        OpenSSL::SSL
        OpenSSL::Crypto
        ZLIB::ZLIB
        Threads::Threads
        ${CMAKE_DL_LIBS}
    )

    set_property(TARGET xgamecoin_tests
        PROPERTY NO_SYSTEM_FROM_IMPORTED TRUE)

    target_include_directories(xgamecoin_tests BEFORE PRIVATE
        "${OPENSSL_INCLUDE_DIR}")

    add_dependencies(xgamecoin_tests xgame_build_info)

    add_test(NAME checkpoints
        COMMAND xgamecoin_tests
        --run_test=Checkpoints_tests
        --log_level=test_suite)
endif()


# Optional Qt graphical wallet.
option(BUILD_GUI "Build XGamecoin graphical wallet" OFF)

if(BUILD_GUI)
    find_package(Qt5 5.15 REQUIRED COMPONENTS
        Core Gui Widgets Network LinguistTools)

    find_path(QRENCODE_INCLUDE_DIR qrencode.h REQUIRED)
    find_library(QRENCODE_LIBRARY NAMES qrencode REQUIRED)

    get_target_property(XGAME_GUI_CORE xgamecoind SOURCES)

    # Core sources use ui_interface.h, which is not a generated Qt form.
    set_source_files_properties(${XGAME_GUI_CORE}
        PROPERTIES SKIP_AUTOUIC ON)

    set_source_files_properties(
        src/wallet.h
        src/ui_interface.h
        PROPERTIES SKIP_AUTOUIC ON)


    add_executable(xgamecoin-qt
        ${XGAME_GUI_CORE}
        src/qt/aboutdialog.cpp
        src/qt/addressbookpage.cpp
        src/qt/addresstablemodel.cpp
        src/qt/askpassphrasedialog.cpp
        src/qt/bitcoin.cpp
        src/qt/bitcoinaddressvalidator.cpp
        src/qt/bitcoinamountfield.cpp
        src/qt/bitcoingui.cpp
        src/qt/bitcoinstrings.cpp
        src/qt/bitcoinunits.cpp
        src/qt/blockbrowser.cpp
        src/qt/clientmodel.cpp
        src/qt/coincontroldialog.cpp
        src/qt/coincontroltreewidget.cpp
        src/qt/csvmodelwriter.cpp
        src/qt/editaddressdialog.cpp
        src/qt/guiutil.cpp
        src/qt/monitoreddatamapper.cpp
        src/qt/notificator.cpp
        src/qt/optionsdialog.cpp
        src/qt/optionsmodel.cpp
        src/qt/overviewpage.cpp
        src/qt/qrcodedialog.cpp
        src/qt/qtipcserver.cpp
        src/qt/qvalidatedlineedit.cpp
        src/qt/qvaluecombobox.cpp
        src/qt/rpcconsole.cpp
        src/qt/sendcoinsdialog.cpp
        src/qt/sendcoinsentry.cpp
        src/qt/signverifymessagedialog.cpp
        src/qt/transactiondesc.cpp
        src/qt/transactiondescdialog.cpp
        src/qt/transactionfilterproxy.cpp
        src/qt/transactionrecord.cpp
        src/qt/transactiontablemodel.cpp
        src/qt/transactionview.cpp
        src/qt/walletmodel.cpp
        src/qt/aboutdialog.h
        src/qt/addressbookpage.h
        src/qt/addresstablemodel.h
        src/qt/askpassphrasedialog.h
        src/qt/bitcoinaddressvalidator.h
        src/qt/bitcoinamountfield.h
        src/qt/bitcoingui.h
        src/qt/bitcoinunits.h
        src/qt/blockbrowser.h
        src/qt/clientmodel.h
        src/qt/coincontroldialog.h
        src/qt/coincontroltreewidget.h
        src/qt/csvmodelwriter.h
        src/qt/editaddressdialog.h
        src/qt/guiconstants.h
        src/qt/guiutil.h
        src/qt/monitoreddatamapper.h
        src/qt/notificator.h
        src/qt/optionsdialog.h
        src/qt/optionsmodel.h
        src/qt/overviewpage.h
        src/qt/qrcodedialog.h
        src/qt/qtipcserver.h
        src/qt/qvalidatedlineedit.h
        src/qt/qvaluecombobox.h
        src/qt/rpcconsole.h
        src/qt/sendcoinsdialog.h
        src/qt/sendcoinsentry.h
        src/qt/signverifymessagedialog.h
        src/qt/transactiondesc.h
        src/qt/transactiondescdialog.h
        src/qt/transactionfilterproxy.h
        src/qt/transactionrecord.h
        src/qt/transactiontablemodel.h
        src/qt/transactionview.h
        src/qt/walletmodel.h
        src/qt/forms/aboutdialog.ui
        src/qt/forms/addressbookpage.ui
        src/qt/forms/askpassphrasedialog.ui
        src/qt/forms/blockbrowser.ui
        src/qt/forms/coincontroldialog.ui
        src/qt/forms/editaddressdialog.ui
        src/qt/forms/optionsdialog.ui
        src/qt/forms/overviewpage.ui
        src/qt/forms/qrcodedialog.ui
        src/qt/forms/rpcconsole.ui
        src/qt/forms/sendcoinsdialog.ui
        src/qt/forms/sendcoinsentry.ui
        src/qt/forms/signverifymessagedialog.ui
        src/qt/forms/transactiondescdialog.ui
    )

    set_target_properties(xgamecoin-qt PROPERTIES
        AUTOMOC ON
        AUTOUIC OFF
        AUTORCC ON
        AUTOUIC_SEARCH_PATHS "${CMAKE_SOURCE_DIR}/src/qt/forms"
    )

    # Explicit UI generation avoids ui_interface.h conflicts.
    qt5_wrap_ui(XGAME_UI_HEADERS
        src/qt/forms/aboutdialog.ui
        src/qt/forms/addressbookpage.ui
        src/qt/forms/askpassphrasedialog.ui
        src/qt/forms/blockbrowser.ui
        src/qt/forms/coincontroldialog.ui
        src/qt/forms/editaddressdialog.ui
        src/qt/forms/optionsdialog.ui
        src/qt/forms/overviewpage.ui
        src/qt/forms/qrcodedialog.ui
        src/qt/forms/rpcconsole.ui
        src/qt/forms/sendcoinsdialog.ui
        src/qt/forms/sendcoinsentry.ui
        src/qt/forms/signverifymessagedialog.ui
        src/qt/forms/transactiondescdialog.ui
    )

    target_sources(xgamecoin-qt PRIVATE ${XGAME_UI_HEADERS})

    target_include_directories(xgamecoin-qt PRIVATE
        src
        src/json
        src/qt
        "${BOOST_HEADERS}"
        "${BDB_INCLUDE_DIR}"
        "${QRENCODE_INCLUDE_DIR}"
        "${CMAKE_CURRENT_BINARY_DIR}"
    )

    target_compile_definitions(xgamecoin-qt PRIVATE
        QT_GUI
        BOOST_THREAD_USE_LIB
        BOOST_SPIRIT_THREADSAFE
        QT_DISABLE_DEPRECATED_BEFORE=0
        USE_QRCODE
        HAVE_BUILD_INFO
    )

    target_link_libraries(xgamecoin-qt PRIVATE
        xgame_leveldb
        ${BOOST_LIBRARIES}
        "${BDB_LIBRARY}"
        "${QRENCODE_LIBRARY}"
        OpenSSL::SSL
        OpenSSL::Crypto
        ZLIB::ZLIB
        Threads::Threads
        Qt5::Core
        Qt5::Gui
        Qt5::Widgets
        Qt5::Network
        ${CMAKE_DL_LIBS}
    )

    set_property(TARGET xgamecoin-qt
        PROPERTY NO_SYSTEM_FROM_IMPORTED TRUE)

    target_include_directories(xgamecoin-qt BEFORE PRIVATE
        "${OPENSSL_INCLUDE_DIR}")

    add_dependencies(xgamecoin-qt xgame_build_info)

    # Generate translations outside the source tree.
    file(GLOB XGAME_TS_FILES CONFIGURE_DEPENDS
        "${CMAKE_CURRENT_SOURCE_DIR}/src/qt/locale/bitcoin_*.ts")

    set(XGAME_RESOURCE_DIR
        "${CMAKE_CURRENT_BINARY_DIR}/qt-resources")

    file(MAKE_DIRECTORY "${XGAME_RESOURCE_DIR}/locale")

    set_source_files_properties(${XGAME_TS_FILES} PROPERTIES
        OUTPUT_LOCATION "${XGAME_RESOURCE_DIR}/locale")

    qt5_add_translation(XGAME_QM_FILES ${XGAME_TS_FILES})

    add_custom_target(xgame_translations
        DEPENDS ${XGAME_QM_FILES})

    # Preserve resource aliases while using build-directory translations.
    file(READ "${CMAKE_CURRENT_SOURCE_DIR}/src/qt/bitcoin.qrc"
        XGAME_QRC_CONTENT)

    string(REPLACE
        ">res/"
        ">${CMAKE_CURRENT_SOURCE_DIR}/src/qt/res/"
        XGAME_QRC_CONTENT "${XGAME_QRC_CONTENT}")

    file(WRITE "${XGAME_RESOURCE_DIR}/bitcoin.qrc"
        "${XGAME_QRC_CONTENT}")

    target_sources(xgamecoin-qt PRIVATE
        "${XGAME_RESOURCE_DIR}/bitcoin.qrc")

    add_dependencies(xgamecoin-qt xgame_translations)


    if(APPLE)
        enable_language(OBJCXX)

        target_sources(xgamecoin-qt PRIVATE
            src/qt/macdockiconhandler.h
            src/qt/macdockiconhandler.mm
        )

        target_compile_definitions(xgamecoin-qt PRIVATE
            MAC_OSX MSG_NOSIGNAL=0)

        target_link_libraries(xgamecoin-qt PRIVATE
            "-framework Foundation"
            "-framework ApplicationServices"
            "-framework AppKit"
        )

        set(XGAME_MAC_ICON
            "${CMAKE_CURRENT_SOURCE_DIR}/src/qt/res/icons/bitcoin.icns")

        set_source_files_properties("${XGAME_MAC_ICON}"
            PROPERTIES MACOSX_PACKAGE_LOCATION Resources)

        target_sources(xgamecoin-qt PRIVATE "${XGAME_MAC_ICON}")

        set_target_properties(xgamecoin-qt PROPERTIES
            MACOSX_BUNDLE_ICON_FILE "bitcoin.icns"
            MACOSX_BUNDLE TRUE
            OUTPUT_NAME "XGamecoin-Qt"
            MACOSX_BUNDLE_BUNDLE_NAME "XGamecoin"
            MACOSX_BUNDLE_GUI_IDENTIFIER "org.xgamecoin.wallet"
            MACOSX_BUNDLE_SHORT_VERSION_STRING "${PROJECT_VERSION}"
            MACOSX_BUNDLE_BUNDLE_VERSION "${PROJECT_VERSION}"
        )
    elseif(UNIX)
        target_compile_definitions(xgamecoin-qt PRIVATE LINUX)
    endif()
endif()


# Windows runtime system libraries.
if(WIN32)
    set(XGAME_WINDOWS_LIBRARIES
        ws2_32
        mswsock
        shlwapi
        iphlpapi
        kernel32
        user32
        gdi32
        comdlg32
        winspool
        winmm
        shell32
        comctl32
        ole32
        oleaut32
        uuid
        rpcrt4
        advapi32
        crypt32
    )

    foreach(target xgamecoind xgamecoin_tests xgamecoin-qt)
        if(TARGET ${target})
            target_link_libraries(${target} PRIVATE
                ${XGAME_WINDOWS_LIBRARIES})

            target_link_options(${target} PRIVATE
                -Wl,--dynamicbase
                -Wl,--nxcompat)
        endif()
    endforeach()
endif()
