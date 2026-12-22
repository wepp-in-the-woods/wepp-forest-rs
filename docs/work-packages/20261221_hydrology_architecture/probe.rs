// Linked only in a disposable, single-deck diagnostic build.
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicU64, Ordering::Relaxed};
use std::time::Instant;

struct Counts;
#[global_allocator]
static ALLOC: Counts = Counts;
static CALLS: AtomicU64 = AtomicU64::new(0);
unsafe impl GlobalAlloc for Counts {
    unsafe fn alloc(&self, l: Layout) -> *mut u8 {
        CALLS.fetch_add(1, Relaxed);
        unsafe { System.alloc(l) }
    }
    unsafe fn dealloc(&self, p: *mut u8, l: Layout) {
        unsafe { System.dealloc(p, l) }
    }
    unsafe fn realloc(&self, p: *mut u8, l: Layout, n: usize) -> *mut u8 {
        CALLS.fetch_add(1, Relaxed);
        unsafe { System.realloc(p, l, n) }
    }
}
static METRICS: [AtomicU64; 13] = [const { AtomicU64::new(0) }; 13];
pub fn count(index: usize, n: usize) {
    METRICS[index].fetch_add(n as u64, Relaxed);
}
pub struct Timer(usize, Instant);
pub fn time(i: usize) -> Timer {
    Timer(i, Instant::now())
}
impl Drop for Timer {
    fn drop(&mut self) {
        count(self.0, self.1.elapsed().as_nanos() as usize);
        if self.0 == 0 {
            eprintln!("PROFILE {:?} {}", METRICS.each_ref().map(|x| x.load(Relaxed)), CALLS.load(Relaxed));
        }
    }
}
