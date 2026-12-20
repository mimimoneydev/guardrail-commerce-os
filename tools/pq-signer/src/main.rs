use ml_dsa::{Generate, KeyExport, Keypair, MlDsa65, SigningKey};
use std::{env, fs, path::Path};

const CONTEXT: &[u8] = b"guardrail-v1";

fn main() {
    let args: Vec<String> = env::args().collect();
    if args.len() < 3 {
        eprintln!("Usage:");
        eprintln!("  pq-signer genkeys <dir>");
        eprintln!("  pq-signer sign <seed-hex> <message-hex> <output-file>");
        std::process::exit(2);
    }

    match args[1].as_str() {
        "genkeys" => {
            let dir = Path::new(&args[2]);
            fs::create_dir_all(dir).expect("create key directory");
            let signing_key = SigningKey::<MlDsa65>::generate();
            let seed: [u8; 32] = signing_key.to_bytes().into();
            let public: [u8; 1952] = signing_key.verifying_key().encode().into();
            fs::write(dir.join("pq_secret.hex"), hex::encode(seed)).expect("write secret");
            fs::write(dir.join("pq_public.hex"), hex::encode(public)).expect("write public");
            println!("Generated ML-DSA-65 keypair in {}", dir.display());
        }
        "sign" => {
            if args.len() != 5 {
                eprintln!("Usage: pq-signer sign <seed-hex> <message-hex> <output-file>");
                std::process::exit(2);
            }
            let seed_hex = args[2].trim();
            let message_hex = args[3].trim();
            let seed_bytes = hex::decode(seed_hex).expect("decode seed hex");
            let message = hex::decode(message_hex).expect("decode message hex");
            let seed: [u8; 32] = seed_bytes.try_into().expect("seed must be 32 bytes");
            let signing_key = SigningKey::<MlDsa65>::from_seed(&seed.into());
            let signature: [u8; 3309] = signing_key
                .expanded_key()
                .sign_deterministic(&message, CONTEXT)
                .expect("sign message")
                .encode()
                .into();
            fs::write(&args[4], hex::encode(signature)).expect("write signature");
            println!("Wrote ML-DSA-65 signature to {}", args[4]);
        }
        other => {
            eprintln!("Unknown command: {other}");
            std::process::exit(2);
        }
    }
}
