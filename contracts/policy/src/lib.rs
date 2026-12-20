#![no_std]

use soroban_sdk::{
    contract, contracterror, contractimpl, contracttype, symbol_short, xdr::ToXdr, Address, Bytes,
    BytesN, Env, Symbol,
};

const DAY: u64 = 86_400;

#[contracterror]
#[derive(Debug, Copy, Clone, PartialEq, Eq, PartialOrd, Ord)]
#[repr(u32)]
pub enum Error {
    Unauthorized = 1,
    Paused = 2,
    PolicyNotFound = 3,
    Revoked = 4,
    Expired = 5,
    MerchantNotAllowed = 6,
    PerTxCapExceeded = 7,
    DailyCapExceeded = 8,
    InvalidAmount = 9,
    PqKeyMissing = 10,
}

pub const PQ_CONTEXT: &[u8] = b"guardrail-v1";

#[contracttype]
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct Policy {
    pub agent: Address,
    pub daily_cap: i128,
    pub per_tx_cap: i128,
    pub allowed_merchant: Address,
    pub expires_at: u64,
    pub spent_today: i128,
    pub last_day: u64,
    pub revoked: bool,
}

#[contracttype]
pub enum DataKey {
    Owner,
    Paused,
    Policy(Address),
    PqKey(Address),
}

#[cfg(test)]
mod test;

#[contract]
pub struct GuardrailPolicy;

#[contractimpl]
impl GuardrailPolicy {
    pub fn __constructor(env: Env, owner: Address) {
        env.storage().instance().set(&DataKey::Owner, &owner);
        env.storage().instance().set(&DataKey::Paused, &false);
    }

    /// Owner grants a scoped spending policy to an agent.
    pub fn set_policy(
        env: Env,
        agent: Address,
        daily_cap: i128,
        per_tx_cap: i128,
        allowed_merchant: Address,
        expires_at: u64,
    ) -> Result<(), Error> {
        Self::require_owner(&env)?;
        if daily_cap <= 0 || per_tx_cap <= 0 || per_tx_cap > daily_cap {
            return Err(Error::InvalidAmount);
        }
        let policy = Policy {
            agent: agent.clone(),
            daily_cap,
            per_tx_cap,
            allowed_merchant,
            expires_at,
            spent_today: 0,
            last_day: env.ledger().timestamp() / DAY,
            revoked: false,
        };
        env.storage()
            .persistent()
            .set(&DataKey::Policy(agent.clone()), &policy);
        env.events().publish(
            (symbol_short!("guardrail"), symbol_short!("set")),
            (agent, daily_cap, per_tx_cap, expires_at),
        );
        Ok(())
    }

    /// Agent asks the policy to authorize one x402 payment.
    /// If this returns Ok, the caller may submit the payment auth entry.
    pub fn authorize_payment(
        env: Env,
        agent: Address,
        merchant: Address,
        amount: i128,
        reference: Symbol,
    ) -> Result<(), Error> {
        agent.require_auth();
        Self::apply_payment_policy(env, agent, merchant, amount, reference)
    }

    fn apply_payment_policy(
        env: Env,
        agent: Address,
        merchant: Address,
        amount: i128,
        reference: Symbol,
    ) -> Result<(), Error> {
        if Self::is_paused(env.clone()) {
            return Err(Error::Paused);
        }
        if amount <= 0 {
            return Err(Error::InvalidAmount);
        }
        let key = DataKey::Policy(agent.clone());
        let mut policy: Policy = env
            .storage()
            .persistent()
            .get(&key)
            .ok_or(Error::PolicyNotFound)?;

        if policy.revoked {
            return Err(Error::Revoked);
        }
        if env.ledger().timestamp() >= policy.expires_at {
            return Err(Error::Expired);
        }
        if merchant != policy.allowed_merchant {
            return Err(Error::MerchantNotAllowed);
        }
        if amount > policy.per_tx_cap {
            return Err(Error::PerTxCapExceeded);
        }

        let today = env.ledger().timestamp() / DAY;
        if today != policy.last_day {
            policy.spent_today = 0;
            policy.last_day = today;
        }
        if policy.spent_today + amount > policy.daily_cap {
            return Err(Error::DailyCapExceeded);
        }

        policy.spent_today += amount;
        env.storage().persistent().set(&key, &policy);
        env.events().publish(
            (symbol_short!("guardrail"), symbol_short!("auth")),
            (agent, merchant, amount, reference),
        );
        Ok(())
    }

    /// Owner registers an ML-DSA-65 public key for an agent.
    /// The key is 1,952 bytes as defined by FIPS 204.
    pub fn set_pq_key(
        env: Env,
        agent: Address,
        pq_key: BytesN<1952>,
    ) -> Result<(), Error> {
        Self::require_owner(&env)?;
        env.storage()
            .persistent()
            .set(&DataKey::PqKey(agent.clone()), &pq_key);
        env.events().publish(
            (symbol_short!("guardrail"), symbol_short!("pqset")),
            agent,
        );
        Ok(())
    }

    /// Canonical hash of a payment intent. Off-chain signers call this view
    /// function and sign the returned 32 bytes with ML-DSA-65.
    pub fn intent_hash(
        env: Env,
        agent: Address,
        merchant: Address,
        amount: i128,
        reference: Symbol,
    ) -> Result<BytesN<32>, Error> {
        let policy: Policy = env
            .storage()
            .persistent()
            .get(&DataKey::Policy(agent.clone()))
            .ok_or(Error::PolicyNotFound)?;

        let mut data = Bytes::new(&env);
        data.append(&agent.to_xdr(&env));
        data.append(&merchant.to_xdr(&env));
        data.append(&amount.to_xdr(&env));
        data.append(&reference.to_xdr(&env));
        data.append(&policy.expires_at.to_xdr(&env));
        data.append(&env.current_contract_address().to_xdr(&env));

        Ok(env.crypto().sha256(&data).to_bytes())
    }

    /// Hybrid mode: verify a quantum-safe signature over the canonical intent,
    /// then apply the normal policy checks. Stellar transaction signatures
    /// remain Ed25519; this adds a post-quantum authorization layer.
    pub fn authorize_payment_pq(
        env: Env,
        agent: Address,
        merchant: Address,
        amount: i128,
        reference: Symbol,
        signature: BytesN<3309>,
    ) -> Result<(), Error> {
        agent.require_auth();
        let pq_key: BytesN<1952> = env
            .storage()
            .persistent()
            .get(&DataKey::PqKey(agent.clone()))
            .ok_or(Error::PqKeyMissing)?;
        let message = Self::intent_hash(
            env.clone(),
            agent.clone(),
            merchant.clone(),
            amount,
            reference.clone(),
        )?;
        env.crypto().ml_dsa_65_verify(
            &pq_key,
            &message.into(),
            &signature,
            &Bytes::from_slice(&env, PQ_CONTEXT),
        );
        env.events().publish(
            (symbol_short!("guardrail"), symbol_short!("pqauth")),
            (agent.clone(), reference.clone()),
        );
        Self::apply_payment_policy(env, agent, merchant, amount, reference)
    }

    /// Owner kills an agent's spending authority immediately.
    pub fn revoke(env: Env, agent: Address) -> Result<(), Error> {
        Self::require_owner(&env)?;
        let key = DataKey::Policy(agent.clone());
        let mut policy: Policy = env
            .storage()
            .persistent()
            .get(&key)
            .ok_or(Error::PolicyNotFound)?;
        policy.revoked = true;
        env.storage().persistent().set(&key, &policy);
        env.events().publish(
            (symbol_short!("guardrail"), symbol_short!("revoke")),
            agent,
        );
        Ok(())
    }

    pub fn pause(env: Env) -> Result<(), Error> {
        Self::require_owner(&env)?;
        env.storage().instance().set(&DataKey::Paused, &true);
        env.events()
            .publish((symbol_short!("guardrail"), symbol_short!("pause")), ());
        Ok(())
    }

    pub fn unpause(env: Env) -> Result<(), Error> {
        Self::require_owner(&env)?;
        env.storage().instance().set(&DataKey::Paused, &false);
        env.events()
            .publish((symbol_short!("guardrail"), symbol_short!("run")), ());
        Ok(())
    }

    pub fn get_policy(env: Env, agent: Address) -> Result<Policy, Error> {
        env.storage()
            .persistent()
            .get(&DataKey::Policy(agent))
            .ok_or(Error::PolicyNotFound)
    }

    pub fn is_paused(env: Env) -> bool {
        env.storage()
            .instance()
            .get(&DataKey::Paused)
            .unwrap_or(false)
    }

    fn require_owner(env: &Env) -> Result<(), Error> {
        let owner: Address = env
            .storage()
            .instance()
            .get(&DataKey::Owner)
            .ok_or(Error::Unauthorized)?;
        owner.require_auth();
        Ok(())
    }
}
