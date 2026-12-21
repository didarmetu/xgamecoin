#define BOOST_TEST_MODULE Bitcoin Test Suite
#include <boost/test/unit_test.hpp>

#include "db.h"
#include "main.h"
#include "wallet.h"
#include "checkpoints.h"
#include <boost/filesystem.hpp>
#include <stdexcept>
#include <cstdlib>

CWallet* pwalletMain;
CClientUIInterface uiInterface;

// Explicit runtime defaults for the isolated test executable.
bool fConfChange = false;
bool fEnforceCanonical = true;
unsigned int nNodeLifespan = 7;
unsigned int nDerivationMethodIndex = 0;
unsigned int nMinerSleep = 500;
bool fUseFastIndex = false;
enum Checkpoints::CPMode CheckpointsMode = Checkpoints::STRICT;

extern bool fPrintToConsole;
extern void noui_connect();

struct TestingSetup {
    boost::filesystem::path testDataDir;

    TestingSetup() {
        testDataDir = boost::filesystem::temp_directory_path() /
            boost::filesystem::unique_path("xgamecoin-tests-%%%%-%%%%-%%%%");

        if (!boost::filesystem::create_directory(testDataDir))
            throw std::runtime_error("Cannot create test data directory");

        mapArgs["-datadir"] = testDataDir.string();

        if (GetDataDir() != testDataDir ||
            GetDataDir(false) != testDataDir)
            throw std::runtime_error("Test data directory isolation failed");

        fPrintToConsole = true;
        fPrintToDebugger = true; // don't want to write to debug.log file
        noui_connect();
        bitdb.MakeMock();
        if (!LoadBlockIndex(true))
            throw std::runtime_error("Test block index initialization failed");
        bool fFirstRun;
        pwalletMain = new CWallet("wallet.dat");
        pwalletMain->LoadWallet(fFirstRun);
        RegisterWallet(pwalletMain);
    }
    ~TestingSetup()
    {
        delete pwalletMain;
        pwalletMain = NULL;
        bitdb.Flush(true);
    }
};

BOOST_GLOBAL_FIXTURE(TestingSetup);

void Shutdown(void* parg)
{
  std::abort();
}

void StartShutdown()
{
  std::abort();
}

