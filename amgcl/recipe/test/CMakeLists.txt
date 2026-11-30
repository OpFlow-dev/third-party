cmake_minimum_required(VERSION 3.18)
project(amgcl_package_test LANGUAGES CXX)

find_package(amgcl REQUIRED)
add_executable(amgcl_solve solve.cpp)
target_link_libraries(amgcl_solve PRIVATE amgcl::amgcl)
target_compile_features(amgcl_solve PRIVATE cxx_std_11)

enable_testing()
add_test(NAME amgcl_solve COMMAND amgcl_solve)
