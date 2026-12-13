#!/usr/bin/env bash
# Compare the production stress functions with identical single-precision operands.
set -euo pipefail
lib=$(realpath "${1:?supply the Forest WQ library build directory}")
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sed -n '/^fn stress(stock: f64/,/^}/p' src/continuous/wq/reaction.rs >"$work/stress.rs"
cd "$work"
cat >probe.f90 <<'FORTRAN'
program probe
    use parm, only: iofe, Nstress, verbose
    implicit none
    real :: stock, target
    integer :: i
    verbose=.false.
    iofe=1
    allocate(Nstress(1))
    do i=1,2
        read(*,*) stock, target
        call computeNutrientStress(stock, target, "N")
        print *, stock, target, Nstress(1)
    end do
end program
FORTRAN
cat >>stress.rs <<'RUST'
fn main() {
    for line in std::io::stdin().lines() {
        let x: Vec<f32> = line.unwrap().split_whitespace()
            .map(|n| n.parse().unwrap()).collect();
        let y = stress(x[0] as f64, x[1] as f64);
        println!("{} {} Forest {} Rust {}", x[0], x[1], x[2], y);
        assert!((y - x[2] as f64).abs() < 1e-6);
    }
}
RUST
gfortran -I"$lib" probe.f90 "$lib/libweppwq.a" -o probe
rustc stress.rs
./probe <<'VALUES' | ./stress
9.48039913 18.9195061
9.3765375141233651 18.919463739424575
VALUES
