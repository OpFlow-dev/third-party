#include <mpi.h>
#include <HYPRE.h>
#include <HYPRE_utilities.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    if (MPI_Init(&argc, &argv) != MPI_SUCCESS) return 1;
    int rank = -1;
    int size = 0;
    if (MPI_Comm_rank(MPI_COMM_WORLD, &rank) != MPI_SUCCESS ||
        MPI_Comm_size(MPI_COMM_WORLD, &size) != MPI_SUCCESS) {
        MPI_Abort(MPI_COMM_WORLD, 1);
        return 1;
    }
    int failed = size != 2;
    failed |= HYPRE_Init() != 0;
    char *version = NULL;
    failed |= HYPRE_Version(&version) != 0 || version == NULL;
    printf("HYPRE rank %d of %d, %s\n", rank, size, version ? version : "missing version");
    free(version);
    failed |= HYPRE_Finalize() != 0;
    fflush(stdout);
    int global_failed = 0;
    if (MPI_Allreduce(&failed, &global_failed, 1, MPI_INT, MPI_LOR,
                      MPI_COMM_WORLD) != MPI_SUCCESS) {
        MPI_Abort(MPI_COMM_WORLD, 1);
        return 1;
    }
    global_failed |= MPI_Finalize() != MPI_SUCCESS;
    return global_failed;
}
