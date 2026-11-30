cmake_minimum_required(VERSION 3.10)
project(tecio_serial_consumer LANGUAGES CXX)

find_package(tecio CONFIG REQUIRED)
add_executable(tecio_serial_consumer tecio.cpp)
target_link_libraries(tecio_serial_consumer PRIVATE tecio::tecio)
target_compile_features(tecio_serial_consumer PRIVATE cxx_std_17)

enable_testing()
add_test(NAME tecio_serial_szl_roundtrip COMMAND tecio_serial_consumer)
