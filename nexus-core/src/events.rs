//! Bus de eventos: cada fenómeno emite un evento con año, tipo y coeficientes.
//! Es la historia emergente del mundo; no es una cola asincrónica.

use std::collections::BTreeMap;

pub type Callback = fn(&Event);

#[derive(Clone, Debug)]
pub struct Event {
    pub year: u64,
    pub event_type: String,
    pub description: String,
    pub event_id: String,
    pub parent_event_ids: Vec<String>,
    pub equation: Option<String>,
    pub rng_branch: Option<String>,
    pub emerged: bool,
}

impl Event {
    pub fn new(year: u64, event_type: &str, description: &str) -> Self {
        Self {
            year,
            event_type: event_type.to_string(),
            description: description.to_string(),
            event_id: String::new(),
            parent_event_ids: Vec::new(),
            equation: None,
            rng_branch: None,
            emerged: false,
        }
    }
    fn json_escape(s: &str) -> String {
        s.replace('\\', "\\\\").replace('"', "\\\"").replace('\n', "\\n")
    }
    pub fn to_json(&self) -> String {
        let parents = self.parent_event_ids.iter()
            .map(|p| format!("\"{}\"", Self::json_escape(p)))
            .collect::<Vec<_>>()
            .join(",");
        format!(
            "{{\"year\":{},\"type\":\"{}\",\"description\":\"{}\",\"event_id\":\"{}\",\"parent_event_ids\":[{}],\"emerged\":{}}}",
            self.year,
            Self::json_escape(&self.event_type),
            Self::json_escape(&self.description),
            Self::json_escape(&self.event_id),
            parents,
            self.emerged,
        )
    }
}

#[derive(Default)]
pub struct EventBus {
    pub log: Vec<Event>,
    pub counts: BTreeMap<String, usize>,
    subs: BTreeMap<String, Vec<Callback>>,
}

impl EventBus {
    pub fn new() -> Self { Self::default() }

    pub fn on(&mut self, event_type: &str, cb: Callback) {
        self.subs.entry(event_type.to_string()).or_default().push(cb);
    }

    pub fn emit(&mut self, event: Event) {
        let key = event.event_type.clone();
        self.log.push(event.clone());
        *self.counts.entry(key.clone()).or_insert(0) += 1;
        if let Some(cbs) = self.subs.get(&key) {
            for cb in cbs {
                cb(&event); // un callback roto no detiene la simulación (fn no puede fallar)
            }
        }
    }

    pub fn of_type(&self, event_type: &str) -> Vec<&Event> {
        self.log.iter().filter(|e| e.event_type == event_type).collect()
    }

    pub fn summary(&self) -> &BTreeMap<String, usize> { &self.counts }

    pub fn export_json(&self) -> String {
        let items: Vec<String> = self.log.iter().map(|e| e.to_json()).collect();
        format!("[{}]", items.join(","))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bus_counts_and_filters() {
        let mut b = EventBus::new();
        b.emit(Event::new(0, "world_generated", "mundo"));
        b.emit(Event::new(100, "climate_settled", "clima"));
        b.emit(Event::new(200, "world_generated", "otro mundo"));
        assert_eq!(b.log.len(), 3);
        assert_eq!(b.summary()["world_generated"], 2);
        assert_eq!(b.of_type("climate_settled").len(), 1);
    }
}
