#include <boost/test/unit_test.hpp>

#include "../checkpoints.h"
#include "../main.h"
#include "../util.h"

BOOST_AUTO_TEST_SUITE(Checkpoints_tests)

BOOST_AUTO_TEST_CASE(mainnet_hardened_checkpoints)
{
    BOOST_REQUIRE(!fTestNet);

    BOOST_CHECK(Checkpoints::CheckHardened(0, hashGenesisBlock));

    BOOST_CHECK(Checkpoints::CheckHardened(250000, uint256("0x45e653413bbc0eb780080b07e7a89e801fe21a93df14d2d43464af773fefc47b")));
    BOOST_CHECK(Checkpoints::CheckHardened(500000, uint256("0x6a37080975f66fdff0fb7a4022f47b176c447f3166fbb52e1347de6fb377cb38")));
    BOOST_CHECK(Checkpoints::CheckHardened(750000, uint256("0x1519539921865f80376c785bf5d9631f448a011871d5c1fcb37cebb79ac05380")));
    BOOST_CHECK(Checkpoints::CheckHardened(1000000, uint256("0xb1d845452627c4448357c04d1cf453d00f2725df0d31a167027b769cb5cedc6c")));
    BOOST_CHECK(Checkpoints::CheckHardened(1250000, uint256("0x60f4b3a61396a25ac7f02aa77da5142d3fb5b090815dd8c51cae846645a4dc89")));
    BOOST_CHECK(Checkpoints::CheckHardened(1500000, uint256("0x806a90bc034f01f95fb4b76a9b60e7d8a00ac7615fa053abc4ba62775a9ec725")));
    BOOST_CHECK(Checkpoints::CheckHardened(1750000, uint256("0x21efe9508f90303eddbcf938ed059738ede02bd67100541a5a45fd65f4d59da2")));
    BOOST_CHECK(Checkpoints::CheckHardened(2000000, uint256("0xb450e0cdfd8ef144fba766840e05baba37abf6648ce0e42f65e03a92a84f3f77")));
    BOOST_CHECK(Checkpoints::CheckHardened(2250000, uint256("0x22a74d73fb519b573036559f7a52ef487f21a62e85f33e82583ca7b880c944ba")));
    BOOST_CHECK(Checkpoints::CheckHardened(2500000, uint256("0xa0720f922bced4bc8c77c3611505856b92722fb50f75a1d3dd11aecb92ddfba5")));
    BOOST_CHECK(Checkpoints::CheckHardened(2750000, uint256("0xaac5fdf5bb5382ccc9572dcf0c359879979920f1046acab92003d5496a8619c8")));
    BOOST_CHECK(Checkpoints::CheckHardened(3000000, uint256("0xb3b861745d73c99cd91e9f54d022f22f474f38619583e3342c2b927d303fcbba")));
    BOOST_CHECK(Checkpoints::CheckHardened(3250000, uint256("0xd5370d041ff458d83c281deddeee0a07e29d4de5676df4faa952eeb8ddb0a227")));
    BOOST_CHECK(Checkpoints::CheckHardened(3500000, uint256("0x8b7304e9b7e2e36bf2b6bfd2f6b1390d1111284df67c5a4a31f0c6fb495d62f0")));
    BOOST_CHECK(Checkpoints::CheckHardened(3750000, uint256("0x90c39cda20d04c8a6b16caabbf5ff0d0a2d2b088eba2c6a6ca473db84e7b8af3")));
    BOOST_CHECK(Checkpoints::CheckHardened(4000000, uint256("0xf618d825bb78638d882dd0bf41a4f1fdce781c575051c7aeb1f123650188708d")));
    BOOST_CHECK(Checkpoints::CheckHardened(4250000, uint256("0xf7e8b2d3b5d847e280b7b7ba6fd4ca0ec09139b4cb106e2ef0861cd04c8e5983")));
    BOOST_CHECK(Checkpoints::CheckHardened(4500000, uint256("0xe59b15ca91fe40b93b806748083b85b2e7f6f953cee79590b5cb7e677ffca686")));
    BOOST_CHECK(Checkpoints::CheckHardened(4750000, uint256("0xa245d88ed9762a6b1ee7ab3a69f10d1a17d4bd5a815336e592177e960c1d8e7b")));
    BOOST_CHECK(Checkpoints::CheckHardened(5000000, uint256("0x751aa2683435ccc78cf8894bb7858bed783d8239f13b835a60275c50a28a8d01")));
    BOOST_CHECK(Checkpoints::CheckHardened(5250000, uint256("0x51816c37d6488574b8141c3558d3ef1c4fe72a31c785bb1c992790533072df60")));

    // Incorrect checkpoint hashes must be rejected.
    BOOST_CHECK(!Checkpoints::CheckHardened(250000, uint256(0)));
    BOOST_CHECK(!Checkpoints::CheckHardened(5250000, uint256(0)));

    // Non-checkpoint heights remain unrestricted by hardened checks.
    BOOST_CHECK(Checkpoints::CheckHardened(250001, uint256(0)));
    BOOST_CHECK(Checkpoints::CheckHardened(5250001, uint256(0)));

    BOOST_CHECK_EQUAL(Checkpoints::GetTotalBlocksEstimate(), 5250000);
}

BOOST_AUTO_TEST_SUITE_END()
