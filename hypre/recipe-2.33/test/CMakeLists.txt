cmake_minimum_required(VERSION 3.21)
project(HYPREFACConsumer LANGUAGES C CXX)

find_package(HYPRE 2.33.0 EXACT CONFIG REQUIRED PATHS "$ENV{PREFIX}" NO_DEFAULT_PATH)

foreach(feature MPI OPENMP)
  if(NOT "${HYPRE_ENABLE_${feature}}" STREQUAL "${EXPECT_${feature}}")
    message(FATAL_ERROR "Unexpected HYPRE ${feature} setting: ${HYPRE_ENABLE_${feature}}")
  endif()
endforeach()

get_target_property(hypre_links HYPRE::HYPRE INTERFACE_LINK_LIBRARIES)
if(EXPECT_MPI AND NOT "MPI::MPI_C" IN_LIST hypre_links)
  message(FATAL_ERROR "The HYPRE target must link MPI::MPI_C transitively")
endif()
if(EXPECT_OPENMP AND NOT "OpenMP::OpenMP_C" IN_LIST hypre_links)
  message(FATAL_ERROR "The HYPRE target must link OpenMP::OpenMP_C transitively")
endif()

add_executable(sstruct_fac ../external/hypre/src/test/sstruct_fac.c)
# Prefer headers from the imported target to system headers in a native install.
set_target_properties(sstruct_fac PROPERTIES
  C_STANDARD 99
  C_STANDARD_REQUIRED ON
  NO_SYSTEM_FROM_IMPORTED ON
)
target_link_libraries(sstruct_fac PRIVATE HYPRE::HYPRE)
