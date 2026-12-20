#![cfg(test)]

use super::*;
use ml_dsa::{Generate, Keypair, MlDsa65, SigningKey};
use soroban_sdk::{
    symbol_short,
    testutils::{Address as _, Ledger},
    Address, BytesN, Env,
};

const NOW: u64 = 1_700_000_000;

fn setup() -> (
    Env,
    GuardrailPolicyClient<'static>,
    Address,
    Address,
    Address,
) {
    let env = Env::default();
    env.mock_all_auths();
    env.ledger().with_mut(|li| li.timestamp = NOW);

    let owner = Address::generate(&env);
    let agent = Address::generate(&env);
    let merchant = Address::generate(&env);
    let contract_id = env.register(GuardrailPolicy, (owner.clone(),));
    let client = GuardrailPolicyClient::new(&env, &contract_id);

    client.set_policy(
        &agent,
        &100,
        &40,
        &merchant,
        &(NOW + 10 * DAY),
    );

    (env, client, owner, agent, merchant)
}

#[test]
fn authorizes_within_policy_and_tracks_spend() {
    let (_env, client, _owner, agent, merchant) = setup();

    client.authorize_payment(&agent, &merchant, &25, &symbol_short!("r1"));
    client.authorize_payment(&agent, &merchant, &25, &symbol_short!("r2"));

    let policy = client.get_policy(&agent);
    assert_eq!(policy.spent_today, 50);
    assert_eq!(policy.revoked, false);
}

#[test]
fn blocks_over_per_tx_cap() {
    let (_env, client, _owner, agent, merchant) = setup();

    assert_eq!(
        client.try_authorize_payment(&agent, &merchant, &41, &symbol_short!("r1")),
        Err(Ok(Error::PerTxCapExceeded))
    );
}

#[test]
fn blocks_unknown_merchant() {
    let (env, client, _owner, agent, _merchant) = setup();
    let other = Address::generate(&env);

    assert_eq!(
        client.try_authorize_payment(&agent, &other, &10, &symbol_short!("r1")),
        Err(Ok(Error::MerchantNotAllowed))
    );
}

#[test]
fn blocks_over_daily_cap() {
    let (_env, client, _owner, agent, merchant) = setup();

    client.authorize_payment(&agent, &merchant, &40, &symbol_short!("r1"));
    client.authorize_payment(&agent, &merchant, &40, &symbol_short!("r2"));
    assert_eq!(
        client.try_authorize_payment(&agent, &merchant, &40, &symbol_short!("r3")),
        Err(Ok(Error::DailyCapExceeded))
    );
}

#[test]
fn owner_can_revoke_immediately() {
    let (_env, client, _owner, agent, merchant) = setup();

    client.revoke(&agent);
    assert_eq!(
        client.try_authorize_payment(&agent, &merchant, &10, &symbol_short!("r1")),
        Err(Ok(Error::Revoked))
    );
}

#[test]
fn blocks_after_expiry() {
    let (env, client, _owner, agent, merchant) = setup();
    env.ledger()
        .with_mut(|li| li.timestamp = NOW + 10 * DAY + 1);

    assert_eq!(
        client.try_authorize_payment(&agent, &merchant, &10, &symbol_short!("r1")),
        Err(Ok(Error::Expired))
    );
}

#[test]
fn daily_spend_resets_next_day() {
    let (env, client, _owner, agent, merchant) = setup();

    client.authorize_payment(&agent, &merchant, &40, &symbol_short!("r1"));
    client.authorize_payment(&agent, &merchant, &40, &symbol_short!("r2"));
    env.ledger()
        .with_mut(|li| li.timestamp = NOW + DAY + 1);

    client.authorize_payment(&agent, &merchant, &40, &symbol_short!("r3"));
    assert_eq!(client.get_policy(&agent).spent_today, 40);
}

#[test]
fn non_owner_cannot_set_policy() {
    let (env, client, _owner, agent, merchant) = setup();
    let intruder = Address::generate(&env);
    env.mock_auths(&[]);

    assert!(client
        .try_set_policy(&intruder, &10, &10, &merchant, &(NOW + DAY))
        .is_err());
    let _ = agent;
}

#[test]
fn ml_dsa_65_hybrid_authorizes_payment() {
    let (_env, client, _owner, agent, merchant) = setup();
    let signing_key = SigningKey::<MlDsa65>::generate();
    let pk_bytes: [u8; 1952] = signing_key.verifying_key().encode().into();
    let public_key = BytesN::from_array(&_env, &pk_bytes);
    client.set_pq_key(&agent, &public_key);

    let message = client
        .intent_hash(&agent, &merchant, &10, &symbol_short!("pq1"))
        .to_array();
    let sig_bytes: [u8; 3309] = signing_key
        .expanded_key()
        .sign_deterministic(&message, PQ_CONTEXT)
        .unwrap()
        .encode()
        .into();
    let signature = BytesN::from_array(&_env, &sig_bytes);

    client.authorize_payment_pq(
        &agent,
        &merchant,
        &10,
        &symbol_short!("pq1"),
        &signature,
    );

    assert_eq!(client.get_policy(&agent).spent_today, 10);
}

#[test]
fn ml_dsa_65_hybrid_rejects_bad_signature() {
    let (env, client, _owner, agent, merchant) = setup();
    let signing_key = SigningKey::<MlDsa65>::generate();
    let pk_bytes: [u8; 1952] = signing_key.verifying_key().encode().into();
    let public_key = BytesN::from_array(&env, &pk_bytes);
    client.set_pq_key(&agent, &public_key);

    let message = client
        .intent_hash(&agent, &merchant, &10, &symbol_short!("pq2"))
        .to_array();
    let mut sig_bytes: [u8; 3309] = signing_key
        .expanded_key()
        .sign_deterministic(&message, PQ_CONTEXT)
        .unwrap()
        .encode()
        .into();
    sig_bytes[0] ^= 0xff;
    let signature = BytesN::from_array(&env, &sig_bytes);

    assert!(client
        .try_authorize_payment_pq(
            &agent,
            &merchant,
            &10,
            &symbol_short!("pq2"),
            &signature,
        )
        .is_err());
}
