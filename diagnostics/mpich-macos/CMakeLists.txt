cmake_minimum_required(VERSION 3.20)
project(mpich_macos_diagnostic LANGUAGES C CXX)

enable_testing()
set(SCENARIO "control" CACHE STRING "Installed consumer to exercise")
set_property(CACHE SCENARIO PROPERTY STRINGS control hypre tecio)

find_package(MPI REQUIRED COMPONENTS C CXX)
if(SCENARIO STREQUAL "control")
  add_executable(mpich_consumer control.c)
  target_link_libraries(mpich_consumer PRIVATE MPI::MPI_C)
elseif(SCENARIO STREQUAL "hypre")
  find_package(HYPRE CONFIG REQUIRED)
  add_executable(mpich_consumer hypre.c)
  target_link_libraries(mpich_consumer PRIVATE HYPRE::HYPRE MPI::MPI_C)
elseif(SCENARIO STREQUAL "tecio")
  find_package(teciompi CONFIG REQUIRED)
  add_executable(mpich_consumer tecio.cpp)
  target_compile_definitions(mpich_consumer PRIVATE TECIOMPI)
  target_compile_features(mpich_consumer PRIVATE cxx_std_17)
  target_link_libraries(mpich_consumer PRIVATE tecio::teciompi)
else()
  message(FATAL_ERROR "SCENARIO must be control, hypre, or tecio")
endif()

add_test(NAME ${SCENARIO}_two_ranks
  COMMAND ${MPIEXEC_EXECUTABLE} ${MPIEXEC_NUMPROC_FLAG} 2
    ${MPIEXEC_PREFLAGS} $<TARGET_FILE:mpich_consumer> ${MPIEXEC_POSTFLAGS})
set_tests_properties(${SCENARIO}_two_ranks PROPERTIES TIMEOUT 45 PROCESSORS 2)
