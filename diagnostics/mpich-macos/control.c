#include <mpi.h>
#include <stdio.h>

int main(int argc, char **argv) {
    if (MPI_Init(&argc, &argv) != MPI_SUCCESS) return 1;
    int rank = -1;
    int size = 0;
    if (MPI_Comm_rank(MPI_COMM_WORLD, &rank) != MPI_SUCCESS ||
        MPI_Comm_size(MPI_COMM_WORLD, &size) != MPI_SUCCESS) {
        MPI_Abort(MPI_COMM_WORLD, 1);
        return 1;
    }
    char version[MPI_MAX_LIBRARY_VERSION_STRING];
    int length = 0;
    if (MPI_Get_library_version(version, &length) != MPI_SUCCESS) {
        MPI_Abort(MPI_COMM_WORLD, 1);
        return 1;
    }
    printf("plain MPI rank %d of %d\n", rank, size);
    if (rank == 0) printf("%.*s\n", length, version);
    fflush(stdout);
    int participants = 0;
    const int present = 1;
    if (MPI_Allreduce(&present, &participants, 1, MPI_INT, MPI_SUM,
                      MPI_COMM_WORLD) != MPI_SUCCESS) {
        MPI_Abort(MPI_COMM_WORLD, 1);
        return 1;
    }
    int failed = size != 2 || participants != 2;
    failed |= MPI_Finalize() != MPI_SUCCESS;
    if (!failed) printf("plain MPI rank %d finalized\n", rank);
    return failed;
}
