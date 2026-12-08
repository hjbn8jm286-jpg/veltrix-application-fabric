//! Thin host bridge over Prisma SOVEREIGN freeze 57c5aa9.
//! Does not reimplement crypto/auth; only exposes create/put/get/grant/revoke/project.

use std::env;
use std::fs;
use std::path::Path;
use std::process::ExitCode;

use prisma_core::seal::{OpenPolicy, KDF_TEST_ONLY};
use prisma_core::{Container, TestSubject, APPEND, READ, REVOKE, WRITE};

fn main() -> ExitCode {
    let args: Vec<String> = env::args().skip(1).collect();
    match run(&args) {
        Ok(()) => ExitCode::SUCCESS,
        Err(err) => {
            eprintln!("fabric-prisma: {err}");
            ExitCode::from(1)
        }
    }
}

fn run(args: &[String]) -> prisma_core::Result<()> {
    let cmd = args.first().map(String::as_str).unwrap_or("help");
    match cmd {
        "pin" => {
            println!("prisma_commit=57c5aa979d755a3119dc63cbc8a5bdafae018a78");
            println!("prisma_core_path=deps/prisma-sovereign-57c5aa9/prisma-core");
            println!("adapter=test-not-vid");
            println!("note=Fabric does not modify Prisma freeze sources");
        }
        "create" => {
            let path = need(args, "--out")?;
            let password = need(args, "--password")?;
            // Host Phase 3A tests use TEST_ONLY KDF explicitly; deploy KDF remains available.
            Container::create_kdf_policy(
                Path::new(&path),
                password.as_bytes(),
                KDF_TEST_ONLY,
                OpenPolicy::TEST,
            )?;
            println!("created {path}");
        }
        "put" => {
            let mut c = open_mut(args)?;
            let partition = need(args, "--partition")?;
            let name = need(args, "--name")?;
            let input = need(args, "--input")?;
            let bytes = fs::read(&input).map_err(|e| prisma_core::Error::Io(e.to_string()))?;
            let id = c.import_raw(&owner(), &partition, &name, &bytes)?;
            println!("put name={name} id={}", hex(&id));
        }
        "get" => {
            let c = open(args)?;
            let subject = subject(args);
            let partition = need(args, "--partition")?;
            let name = need(args, "--name")?;
            let out = need(args, "--output")?;
            let body = c.read_named(&subject, &partition, &name)?;
            fs::write(&out, &body).map_err(|e| prisma_core::Error::Io(e.to_string()))?;
            println!("bytes={}", body.len());
        }
        "grant" => {
            let mut c = open_mut(args)?;
            let rights = parse_rights(&need(args, "--rights")?)?;
            c.grant(
                &owner(),
                &need(args, "--subject")?,
                &need(args, "--partition")?,
                rights,
            )?;
            println!("granted generation={}", c.generation());
        }
        "revoke" => {
            let mut c = open_mut(args)?;
            // Remove the named rights from the subject (owner must already hold REVOKE).
            let rights = parse_rights(&need(args, "--rights")?)?;
            c.revoke(
                &owner(),
                &need(args, "--subject")?,
                &need(args, "--partition")?,
                rights,
            )?;
            println!("revoked generation={}", c.generation());
        }
        "project" => {
            let c = open(args)?;
            let view = c.project(&subject(args))?;
            for part in view.partitions {
                println!(
                    "partition={} objects={}",
                    part.partition_id,
                    part.objects.len()
                );
                for obj in part.objects {
                    println!("  {} bytes={}", obj.name, obj.body.len());
                }
            }
        }
        "generation" => {
            let c = open(args)?;
            println!("generation={}", c.generation());
        }
        _ => {
            eprintln!(
                "usage: fabric-prisma pin|create|put|get|grant|revoke|project|generation"
            );
            return Err(prisma_core::Error::Unsupported("command"));
        }
    }
    Ok(())
}

fn open(args: &[String]) -> prisma_core::Result<Container> {
    Container::open_policy(
        Path::new(&need(args, "--container")?),
        need(args, "--password")?.as_bytes(),
        OpenPolicy::TEST,
    )
}

fn open_mut(args: &[String]) -> prisma_core::Result<Container> {
    open(args)
}

fn owner() -> TestSubject {
    TestSubject::new("owner")
}

fn subject(args: &[String]) -> TestSubject {
    TestSubject::new(flag(args, "--subject").unwrap_or_else(|| "owner".into()))
}

fn need(args: &[String], name: &str) -> prisma_core::Result<String> {
    flag(args, name).ok_or(prisma_core::Error::BadLength)
}

fn flag(args: &[String], name: &str) -> Option<String> {
    args.iter()
        .position(|a| a == name)
        .and_then(|i| args.get(i + 1))
        .cloned()
}

fn parse_rights(text: &str) -> prisma_core::Result<u32> {
    let mut rights = 0u32;
    for part in text.split(',') {
        rights |= match part.trim() {
            "read" => READ,
            "append" => APPEND,
            "write" => WRITE,
            "revoke" => REVOKE,
            "" => 0,
            _ => return Err(prisma_core::Error::Unsupported("rights")),
        };
    }
    if rights == 0 {
        return Err(prisma_core::Error::Denied);
    }
    Ok(rights)
}

fn hex(bytes: &[u8]) -> String {
    bytes.iter().map(|b| format!("{b:02x}")).collect()
}
