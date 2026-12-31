// SPDX-License-Identifier: Apache-2.0
// Compatible server for the keyboard daemon. Input: 16 kHz mono PCM16 WAV.
use std::{env, io::{self, BufRead, Write}, path::PathBuf};
use tinyasr::{Models, Transcription};

fn recognize(models: &Models, path: &str, lang: &str, beam: usize) -> Result<String,String> {
    let b = std::fs::read(path).map_err(|_| "cannot read WAV")?;
    if b.len() < 44 || &b[..4] != b"RIFF" || &b[8..12] != b"WAVE" {
        return Err("expected RIFF WAV".into());
    }
    let mut pos = 12;
    let mut pcm16 = false;
    while pos + 8 <= b.len() {
        let id = &b[pos..pos+4];
        let n = u32::from_le_bytes(b[pos+4..pos+8].try_into().unwrap()) as usize;
        pos += 8;
        let part = b.get(pos..pos+n).ok_or("truncated WAV")?;
        if id == b"fmt " && n >= 16 {
            pcm16 = part[..8] == [1,0,1,0,128,62,0,0] && part[14..16] == [16,0];
        }
        if id == b"data" && pcm16 && n % 2 == 0 {
            let audio: Vec<f32> = part.chunks_exact(2)
                .map(|s| i16::from_le_bytes([s[0],s[1]]) as f32 / 32768.0).collect();
            let mut t = Transcription::new(models,lang,beam)?;
            t.push(&audio);
            t.finish();
            let mut text = String::new();
            for w in t.flatten() {
                if !w.join && !text.is_empty() { text.push(' '); }
                text.push_str(&w.text);
            }
            return Ok(text.split_whitespace().collect::<Vec<_>>().join(" "));
        }
        pos += n + n % 2;
    }
    Err("expected mono PCM16 16000 Hz".into())
}

fn main() -> Result<(),Box<dyn std::error::Error>> {
    let args: Vec<_> = env::args().collect();
    let arg = |key: &str| args.windows(2).find(|a| a[0] == key).map(|a| a[1].as_str());
    if !args.iter().any(|a| a == "--server") { return Err("requires --server".into()); }
    let dir = PathBuf::from(arg("--dir").ok_or("requires --dir")?);
    let lang = arg("--lang").unwrap_or("zh");
    let beam = arg("--beam").unwrap_or("4").parse()?;
    let mut m = Models::load_file(dir.join("zh.tzf"),dir.join("silero_vad.onnx"))?;
    m.set_threads(arg("--threads").unwrap_or("6").parse()?);
    println!("READY");
    io::stdout().flush()?;
    for path in io::stdin().lock().lines() {
        match recognize(&m,&path?,lang,beam) {
            Ok(s) => println!("OK {s}"),
            Err(e) => println!("ERR {e}"),
        }
        io::stdout().flush()?;
    }
    Ok(())
}
