#include <TECIO.h>
#include <mpi.h>
#include <cstdio>

static void require(int code, const char *operation) {
    if (code != 0) {
        std::fprintf(stderr, "%s failed with code %d\n", operation, code);
        MPI_Abort(MPI_COMM_WORLD, 1);
    }
}

int main(int argc, char **argv) {
    if (MPI_Init(&argc, &argv) != MPI_SUCCESS) return 1;
    int rank = -1;
    int size = 0;
    require(MPI_Comm_rank(MPI_COMM_WORLD, &rank), "MPI_Comm_rank");
    require(MPI_Comm_size(MPI_COMM_WORLD, &size), "MPI_Comm_size");
    require(size != 2, "exactly two ranks");
    std::printf("TecIO rank %d of %d\n", rank, size);
    std::fflush(stdout);

    const int32_t main_rank = 0;
    const char *path = "mpich-consumer.szplt";
    void *file = nullptr;
    require(tecFileWriterOpen(path, "Conda MPI test", "x", FILEFORMAT_SZL,
                             FILETYPE_FULL, 2, nullptr, &file), "tecFileWriterOpen");
    require(tecMPIInitialize(file, MPI_COMM_WORLD, main_rank), "tecMPIInitialize");
    if (rank == main_rank) {
        int32_t zone = 0;
        require(tecZoneCreateIJK(file, "line", 2, 1, 1, nullptr, nullptr, nullptr,
                                nullptr, 0, 0, 0, &zone), "tecZoneCreateIJK");
        require(tecZoneMapPartitionsToMPIRanks(file, zone, 1, &main_rank),
                "tecZoneMapPartitionsToMPIRanks");
        const double values[] = {0.0, 1.0};
        require(tecZoneVarWriteDoubleValues(file, zone, 1, 0, 2, values),
                "tecZoneVarWriteDoubleValues");
    }
    require(tecFileWriterClose(&file), "tecFileWriterClose");

    if (rank == main_rank) {
        require(tecFileReaderOpen(path, &file), "tecFileReaderOpen");
        int32_t zones = 0;
        int32_t variables = 0;
        int64_t count = 0;
        double values[2] = {-1.0, -1.0};
        require(tecDataSetGetNumZones(file, &zones), "tecDataSetGetNumZones");
        require(tecDataSetGetNumVars(file, &variables), "tecDataSetGetNumVars");
        require(tecZoneVarGetNumValues(file, 1, 1, &count), "tecZoneVarGetNumValues");
        require(zones != 1 || variables != 1 || count != 2, "readback dimensions");
        require(tecZoneVarGetDoubleValues(file, 1, 1, 1, 2, values),
                "tecZoneVarGetDoubleValues");
        require(values[0] != 0.0 || values[1] != 1.0, "readback values");
        require(tecFileReaderClose(&file), "tecFileReaderClose");
        std::puts("TecIO collective write and readback verified x = [0, 1]");
        std::fflush(stdout);
    }
    require(MPI_Barrier(MPI_COMM_WORLD), "MPI_Barrier after readback");
    return MPI_Finalize() != MPI_SUCCESS;
}
