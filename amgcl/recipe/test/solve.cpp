#include <amgcl/adapter/crs_tuple.hpp>
#include <amgcl/amg.hpp>
#include <amgcl/backend/builtin.hpp>
#include <amgcl/coarsening/smoothed_aggregation.hpp>
#include <amgcl/make_solver.hpp>
#include <amgcl/relaxation/spai0.hpp>
#include <amgcl/solver/cg.hpp>
#include <cmath>
#include <iostream>
#include <tuple>
#include <vector>

int main() {
    using Backend = amgcl::backend::builtin<double>;
    using Solver = amgcl::make_solver<
        amgcl::amg<Backend, amgcl::coarsening::smoothed_aggregation,
                   amgcl::relaxation::spai0>,
        amgcl::solver::cg<Backend>>;
    std::vector<int> rows{0, 2, 4};
    std::vector<int> cols{0, 1, 0, 1};
    std::vector<double> values{2, -1, -1, 2};
    std::vector<double> rhs{1, 0};
    std::vector<double> result(2);
    const int size = static_cast<int>(rhs.size());
    Solver solve(std::tie(size, rows, cols, values));
    const auto convergence = solve(rhs, result);
    const double residual = std::get<1>(convergence);
    std::cout << "residual=" << residual << " solution=" << result[0]
              << ',' << result[1] << '\n';
    return !std::isfinite(residual) || residual > 1e-8 ||
           !(std::abs(result[0] - 2.0 / 3.0) < 1e-8) ||
           !(std::abs(result[1] - 1.0 / 3.0) < 1e-8);
}
