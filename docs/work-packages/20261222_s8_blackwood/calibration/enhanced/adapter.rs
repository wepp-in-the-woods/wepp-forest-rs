pub fn params(slope:f64, lai:f64, height:f64, cover:f64)->CellParameters{
    let p=CellParameters{slope,friction_coefficient_ko:500.,drag_coefficient:1.,
        element_tip_height_m:0.06,roughness_concentration:cover,leaf_area_index:lai,
        canopy_height_m:height,vegetation_drag_coefficient:1.,manning_n:0.};
    p.validate().unwrap();
    p
}

thread_local!{
    static CURRENT:std::cell::Cell<Option<CellParameters>>=const{std::cell::Cell::new(None)};
}

pub fn set(slope:f32,lai:f32,height:f32,factor:usize){
    CURRENT.set(if factor>1 {Some(params(slope.into(),lai.into(),height.into(),factor as f64/100.))}else{None});
}
pub fn current()->Option<CellParameters>{ CURRENT.get() }

impl CellParameters {
    // For all four contributions, 3 f + h df/dh + 3 q df/dq >= 0,
    // hence the local implicit derivative is bounded by 3 q/h.
    // Bound velocity independently by form drag and each skin branch.
    pub fn speed_limit(self,h:f64,term:f64)->f64 {
        if h<=DRY_DEPTH_M {return 0.}
        let g=8.*GRAVITY_M_S2*self.slope;
        let form=(g*self.element_tip_height_m*std::f64::consts::PI/
            (16.*self.drag_coefficient*self.roughness_concentration)).sqrt();
        let lam=g*h*h/((self.friction_coefficient_ko+term)*KINEMATIC_VISCOSITY_M2_S);
        let turbulent=((g/(3.19*KINEMATIC_VISCOSITY_M2_S.powf(0.45))).sqrt()*depth_pow_3_2(h)).powf(1./0.775);
        let skin=if turbulent>KINEMATIC_VISCOSITY_M2_S*SKIN_REGIME_REYNOLDS_THRESHOLD{
            lam.max(turbulent/h)
        }else{lam};
        3.*form.min(skin)/CFL_TARGET
    }

    pub fn local(self,h:f64,prior:&mut f64,term:f64,step_dx:f64)->f64{
        let v=self.alpha_q_celerity(h,*prior,term).or_else(|_|{
            RESTARTS.set(RESTARTS.get()+1);
            self.alpha_q_celerity(h,0.,term)
        }).unwrap_or_else(|e|panic!(
            "{e:?} p={self:?} h={h} prior={} term={term}",*prior));
        assert!(v.celerity*step_dx<=1.,"CFL {} {h} {self:?}",v.celerity*step_dx);
        *prior=v.q;
        v.alpha
    }
}

thread_local! {pub static RESTARTS:std::cell::Cell<u64>=const{std::cell::Cell::new(0)};}
