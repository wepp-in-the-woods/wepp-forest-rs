//! Private to one worker and one invocation. Never used for interchange.
//! Count full windows in memory so a short read fails instead of ending a hill.
use super::*;
use bincode::serde::{decode_from_std_read, encode_into_std_write};
use snap::{read::FrameDecoder, write::FrameEncoder};
use std::io::{BufReader, BufWriter, Seek};
use tempfile::NamedTempFile;

// Budget for 1,000 years on a single OFE without chemistry. At most six
// daily rows (WAT, SOIL, ELEMENT, EBE, PASS, PEAK), 1,001 water years
// and five particle classes. Wider histories backpressure at this limit.
pub(super) const MAX_WINDOWS: usize = (1000 * 366 * 6 + 1001 + 5usize).div_ceil(WINDOW);

pub(super) struct Spill {
    file: BufWriter<FrameEncoder<NamedTempFile>>,
    pub windows: usize,
}

impl Spill {
    pub fn new(dataset: &Dataset) -> Result<Self> {
        Ok(Self {
            file: BufWriter::new(FrameEncoder::new(dataset.spill_file()?)),
            windows: 0,
        })
    }

    pub fn append(&mut self, rows: &mut Vec<Observation>) -> Result<()> {
        debug_assert_eq!(rows.len(), WINDOW);
        for row in rows.drain(..) {
            encode_into_std_write(row, &mut self.file, bincode::config::standard())?;
        }
        self.windows += 1;
        Ok(())
    }

    pub fn replay(
        mut self,
        tables: &mut Tables,
        mut advanced: impl FnMut() -> Result<()>,
    ) -> Result<()> {
        self.file.flush()?;
        let file = self.file.get_mut().get_mut();
        file.rewind()?;
        let mut input = BufReader::new(FrameDecoder::new(BufReader::new(file)));
        for _ in 0..self.windows {
            for _ in 0..WINDOW {
                tables.push(decode_from_std_read(
                    &mut input,
                    bincode::config::standard(),
                )?)?;
            }
            advanced()?;
        }
        Ok(())
    }
}
