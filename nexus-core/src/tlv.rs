//! Genoma TLV abierto — misma especificación que `codigo/core/genome_tlv.py`.
//! HEADER = MAGIC(1) | VERSION(1) | n_bloques(1) | CHECKSUM(1)
//! BLOQUE = tag(1) | longitud(1) | payload(longitud)

use std::collections::BTreeMap;

pub const MAGIC: u8 = 0x4E;
pub const VERSION: u8 = 2;

fn checksum(header3: &[u8], body: &[u8]) -> u8 {
    let mut x: u8 = 0;
    for b in header3.iter().chain(body.iter()) {
        x ^= *b;
    }
    x
}

pub fn encode(blocks: &BTreeMap<u8, Vec<u8>>) -> Result<Vec<u8>, String> {
    let mut body: Vec<u8> = Vec::new();
    for (tag, payload) in blocks.iter() {
        if payload.len() > 255 {
            return Err(format!("bloque demasiado largo: tag {}", tag));
        }
        if blocks.len() > 255 {
            return Err("demasiados bloques".to_string());
        }
        body.push(*tag);
        body.push(payload.len() as u8);
        body.extend_from_slice(payload);
    }
    let header3 = [MAGIC, VERSION, blocks.len() as u8];
    let chk = checksum(&header3, &body);
    let mut out = Vec::with_capacity(4 + body.len());
    out.extend_from_slice(&header3);
    out.push(chk);
    out.extend_from_slice(&body);
    Ok(out)
}

pub fn decode(data: &[u8]) -> Result<BTreeMap<u8, Vec<u8>>, String> {
    if data.len() < 4 {
        return Err("genoma demasiado corto".to_string());
    }
    if data[0] != MAGIC || data[1] != VERSION {
        return Err("genoma con magic/version desconocidos".to_string());
    }
    let n = data[2] as usize;
    let body = &data[4..];
    if data[3] != checksum(&data[..3], body) {
        return Err("checksum de genoma inválido".to_string());
    }
    let mut out: BTreeMap<u8, Vec<u8>> = BTreeMap::new();
    let mut pos = 0usize;
    for _ in 0..n {
        if pos + 2 > body.len() {
            return Err("bloque truncado".to_string());
        }
        let tag = body[pos];
        let length = body[pos + 1] as usize;
        pos += 2;
        if pos + length > body.len() {
            return Err("payload truncado".to_string());
        }
        out.insert(tag, body[pos..pos + length].to_vec());
        pos += length;
    }
    if pos != body.len() {
        return Err("bytes sobrantes tras los bloques declarados".to_string());
    }
    Ok(out)
}
