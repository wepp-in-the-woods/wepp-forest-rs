include!("loss.rs");
include!("integral.rs");
fn main() {
    println!("dt,kv,left,center,right,source,room,down,horizontal");
    let dt = 0.125;
    for kv in [0., 2., 20.] {
        let law = BinLaw {
            dt,
            kv,
            kh: 1.,
            vertical: 100.,
            horizontal: 100.,
        };
        for [l, w, r] in [
            [-1.25, -1., -0.75],
            [-0.875, -0.5, -0.125],
            [-0.125, -0.5, -0.875],
            [-0.25, 0., 0.25],
            [0.25, 0., -0.25],
            [0.5, 1., 1.5],
            [1.5, 1., 0.5],
            [1.5, 1., 2.],
        ] {
            let rate = 8.;
            let free = 100.;
            let (q, h) = law.integrated([l, w, r], rate, free);
            println!("{dt},{kv},{l},{w},{r},{rate},{free},{q},{h}");
        }
        let rate = kv + 1.;
        let (q, h) = law.integrated([1.5, 1., 0.5], rate, 0.);
        assert_eq!((q, h), law.solve(1., rate, law.kh));
        println!("{dt},{kv},1.5,1,0.5,{rate},0,{q},{h}");
    }
}
