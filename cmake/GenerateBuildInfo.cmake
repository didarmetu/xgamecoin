find_package(Git QUIET)

set(BUILD_DESC "v${VERSION}-dev")
set(BUILD_DATE "unknown")

if(GIT_FOUND)
    execute_process(
        COMMAND "${GIT_EXECUTABLE}" rev-parse --short HEAD
        WORKING_DIRECTORY "${SOURCE_DIR}"
        OUTPUT_VARIABLE GIT_HASH
        OUTPUT_STRIP_TRAILING_WHITESPACE
        RESULT_VARIABLE GIT_RESULT
        ERROR_QUIET
    )

    if(GIT_RESULT EQUAL 0)
        set(BUILD_DESC "v${VERSION}-dev-g${GIT_HASH}")

        execute_process(
            # Ignore untracked build artifacts and CI logs.
            COMMAND "${GIT_EXECUTABLE}" status --porcelain --untracked-files=no
            WORKING_DIRECTORY "${SOURCE_DIR}"
            OUTPUT_VARIABLE GIT_DIRTY
            OUTPUT_STRIP_TRAILING_WHITESPACE
        )

        execute_process(
            COMMAND "${GIT_EXECUTABLE}" describe --tags --exact-match HEAD
            WORKING_DIRECTORY "${SOURCE_DIR}"
            OUTPUT_VARIABLE GIT_TAG
            OUTPUT_STRIP_TRAILING_WHITESPACE
            ERROR_QUIET
        )

        if(NOT "${GIT_DIRTY}" STREQUAL "")
            string(APPEND BUILD_DESC "-dirty")
        elseif("${GIT_TAG}" STREQUAL "v${VERSION}")
            set(BUILD_DESC "v${VERSION}")
        endif()

        execute_process(
            COMMAND "${GIT_EXECUTABLE}" log -1 --format=%ci
            WORKING_DIRECTORY "${SOURCE_DIR}"
            OUTPUT_VARIABLE BUILD_DATE
            OUTPUT_STRIP_TRAILING_WHITESPACE
        )
    endif()
endif()

set(CONTENT "#define BUILD_DESC \"${BUILD_DESC}\"\n#define BUILD_DATE \"${BUILD_DATE}\"\n")

file(CONFIGURE
    OUTPUT "${OUTPUT_FILE}"
    CONTENT "${CONTENT}"
    @ONLY
)
