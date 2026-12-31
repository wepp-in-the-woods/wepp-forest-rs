// A replay checkpoint binds the immutable forcing and clock. Rebuild the
// full state from day one, then verify before accepting any restored volume.
use super::*;
use serde_json::{Value, json};
use sha2::{Digest, Sha256};

fn hash(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
fn record(values: Value) -> Value {
    json!({"sha256":hash(&serde_json::to_vec(&values).unwrap()),"values":values})
}
fn bits(v: f64) -> String {
    format!("{:016x}", v.to_bits())
}
fn decode(v: &Value) -> Result<f64> {
    let x = f64::from_bits(u64::from_str_radix(
        v.as_str().ok_or("missing volume")?,
        16,
    )?);
    if !x.is_finite() || x < 0. {
        return Err("invalid restart storage".into());
    }
    Ok(x)
}
pub(super) struct Checkpoint {
    stage: PathBuf,
    key: Value,
    resume: Option<(Value, Vec<u8>)>,
}
impl Checkpoint {
    pub(super) fn new(
        stage: &Path,
        deck: &Path,
        files: &[PathBuf],
        passes: &PassStore,
        run: &runfile::Watershed,
        hydraulic: &Path,
        resume: Option<&Path>,
    ) -> Result<Self> {
        let parent = files[0].parent().unwrap();
        if !files.iter().all(|p| p.parent() == Some(parent)) {
            return Err("separate hill generations".into());
        }
        let receipt: Value = serde_json::from_slice(&fs::read(parent.join("H.recharge.json"))?)?;
        let hill = &receipt["hill"];
        let pass_keys = passes
            .identities()
            .map(|(id, digest)| json!([id, digest.map(|x| format!("{x:02x}")).concat()]))
            .collect::<Vec<_>>();
        let v = &receipt["receipt"]["values"];
        if record(hill["values"].clone()) != *hill
            || record(v.clone()) != receipt["receipt"]
            || v[0] != "wepp-forest-recharge-receipt-v1"
            || v[1] != hill["sha256"]
            || v[2] != json!(pass_keys)
            || hill["values"][1] != json!([3, 0, "wepp-forest-rs/interval-recharge-v1", 0])
        {
            return Err("invalid recharge receipt or changed pass".into());
        }
        let i = &run.inputs;
        let dir = deck.parent().unwrap();
        let mut inputs = std::collections::BTreeMap::new();
        for (k, name) in [
            ("channel", &i.channel),
            ("chaninp", &i.chaninp),
            ("structure", &i.structure),
            ("management", &i.management),
            ("slope", &i.slope),
            ("soil", &i.soil),
            ("climate", &i.climate),
        ] {
            inputs.insert(k, hash(&fs::read(dir.join(name))?));
        }
        for (k, path) in [("frost", &i.frost), ("pmetpara", &i.pmetpara)] {
            if let Some(p) = path {
                inputs.insert(k, hash(&fs::read(dir.join(p))?));
            }
        }
        inputs.insert("channel.hydraulics", hash(&fs::read(hydraulic)?));
        inputs.insert("run", hash(&fs::read(deck)?));
        let key = record(json!([
            "wepp-forest-recharge-cache-v1",
            receipt["receipt"]["sha256"],
            "wepp-forest-watershed-runfile-v2",
            "wepp-forest-channel-groundwater-v1",
            "wepp-forest-reach-groundwater-v1",
            "wepp-forest-gauge-groundwater-v1",
            "wepp-forest-gauge-interval-v1",
            hash(&fs::read(std::env::current_exe()?)?),
            inputs.into_iter().collect::<Vec<_>>()
        ]));
        let resume = if let Some(file) = resume {
            let state: Value = serde_json::from_slice(&fs::read(file)?)?;
            let name = file
                .file_name()
                .unwrap()
                .to_str()
                .ok_or("invalid checkpoint name")?
                .replace("groundwater.restart.json", "channel.replay.json");
            let channel = fs::read(file.with_file_name(name))?;
            if state["watershed"] != key
                || state["restart"] != record(state["restart"]["values"].clone())
                || state["restart"]["values"][6] != hash(&channel)
            {
                return Err("restart key or channel digest mismatch".into());
            }
            Some((state, channel))
        } else {
            None
        };
        Ok(Self {
            stage: stage.to_owned(),
            key,
            resume,
        })
    }
    pub(super) fn boundary(
        &mut self,
        date: NaiveDate,
        channels: &[ChannelState],
        laws: &[gw::Reach],
        stocks: &mut [gw::Stock],
        regional: &mut f64,
        last: bool,
    ) -> Result<()> {
        let prefix = date.to_string();
        // Immutable prefix plus a signature of the replayed channel trajectory.
        let mut state = Vec::new();
        for (i, ch) in channels.iter().enumerate() {
            let mut loads = Vec::new();
            ch.loose
                .as_ref()
                .unwrap()
                .report_terminal(i as i32 + 1, &mut loads)?;
            state.push(json!([
                bits(ch.water.stock()),
                bits(ch.reach.storage),
                ch.reach.nodes,
                ch.reach.prev_outlet,
                ch.bed.depth_ft,
                ch.bed.bottom,
                hash(&loads)
            ]));
        }
        let bytes = serde_json::to_vec(&json!([
            "channel-replay-v1",
            self.key["sha256"],
            prefix,
            state
        ]))?;
        let handoff = json!({"watershed":self.key,"restart":record(json!(["wepp-forest-recharge-restart-v1",self.key["sha256"],prefix,
            stocks.iter().map(|s|bits(s.shallow())).collect::<Vec<_>>(),stocks.iter().map(|s|bits(s.pending())).collect::<Vec<_>>(),bits(*regional),hash(&bytes)]))});
        if let Some((saved, channel)) = &self.resume
            && saved["restart"]["values"][2] == prefix
        {
            if last || saved != &handoff || channel != &bytes {
                return Err("replayed channel or restart state mismatch".into());
            }
            let v = &saved["restart"]["values"];
            let restored = laws
                .iter()
                .enumerate()
                .map(|(i, law)| -> Result<_> {
                    Ok(law.restore(decode(&v[3][i])?, decode(&v[4][i])?)?)
                })
                .collect::<Result<Vec<_>>>()?;
            *regional = decode(&v[5])?;
            stocks.copy_from_slice(&restored);
            self.resume = None;
        }
        let dir = if last {
            self.stage.clone()
        } else {
            self.stage.join("interchange")
        };
        let tag = if last {
            String::new()
        } else {
            format!("{prefix}.")
        };
        fs::write(dir.join(format!("{tag}channel.replay.json")), bytes)?;
        fs::write(
            dir.join(format!("{tag}groundwater.restart.json")),
            serde_json::to_vec(&handoff)?,
        )?;
        Ok(())
    }
    pub(super) fn finish(self) -> Result<()> {
        if self.resume.is_some() {
            return Err("checkpoint date outside continuation".into());
        }
        Ok(())
    }
}
