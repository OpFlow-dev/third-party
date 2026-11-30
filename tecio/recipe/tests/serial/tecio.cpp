#include <TECIO.h>
#include <filesystem>
#include <iostream>

int main() {
    const char *path = "recipe-consumer.szplt";
    void *file = nullptr;
    if (tecFileWriterOpen(path, "Conda test", "x", FILEFORMAT_SZL, FILETYPE_FULL,
                          2, nullptr, &file) != 0) return 1;
    int32_t zone = 0;
    if (tecZoneCreateIJK(file, "line", 2, 1, 1, nullptr, nullptr, nullptr,
                         nullptr, 0, 0, 0, &zone) != 0) return 2;
    const double values[] = {0.0, 1.0};
    if (tecZoneVarWriteDoubleValues(file, zone, 1, 0, 2, values) != 0) return 3;
    if (tecFileWriterClose(&file) != 0) return 4;
    if (std::filesystem::file_size(path) == 0) return 5;

    if (tecFileReaderOpen(path, &file) != 0) return 6;
    int32_t num_zones = 0;
    int32_t num_vars = 0;
    int64_t num_values = 0;
    if (tecDataSetGetNumZones(file, &num_zones) != 0 || num_zones != 1) return 7;
    if (tecDataSetGetNumVars(file, &num_vars) != 0 || num_vars != 1) return 8;
    if (tecZoneVarGetNumValues(file, 1, 1, &num_values) != 0 || num_values != 2) return 9;
    double actual[] = {-1.0, -1.0};
    if (tecZoneVarGetDoubleValues(file, 1, 1, 1, 2, actual) != 0) return 10;
    if (actual[0] != 0.0 || actual[1] != 1.0) return 11;
    if (tecFileReaderClose(&file) != 0) return 12;
    std::cout << "SZL round trip passed: one zone, one variable, values [0, 1]\n";
}
