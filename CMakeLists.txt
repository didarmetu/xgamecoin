cmake_minimum_required(VERSION 3.20)
project(XGamecoin VERSION 1.1.0 LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(WIN32)
    message(FATAL_ERROR "Windows support is pending platform validation")
endif()

find_package(Threads REQUIRED)
find_package(OpenSSL 3 REQUIRED)
find_package(ZLIB REQUIRED)
set(BOOST_ROOT "" CACHE PATH "Boost installation prefix")
find_path(BOOST_HEADERS boost/version.hpp HINTS "${BOOST_ROOT}/include" REQUIRED)
set(BOOST_LIBRARIES "")
foreach(component system filesystem program_options thread chrono)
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
    src/leveldb/util/env_posix.cc
    src/leveldb/util/filter_policy.cc
    src/leveldb/util/hash.cc
    src/leveldb/util/histogram.cc
    src/leveldb/util/logging.cc
    src/leveldb/util/options.cc
    src/leveldb/util/status.cc
    src/leveldb/port/port_posix.cc
    src/leveldb/helpers/memenv/memenv.cc
)
target_include_directories(xgame_leveldb PUBLIC src/leveldb/include src/leveldb/helpers PRIVATE src/leveldb)
target_compile_definitions(xgame_leveldb PRIVATE LEVELDB_PLATFORM_POSIX)
if(APPLE)
    target_compile_definitions(xgame_leveldb PRIVATE OS_MACOSX)
else()
    target_compile_definitions(xgame_leveldb PRIVATE OS_LINUX)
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
