import json
import os

from django.conf import settings
from web3 import Web3, HTTPProvider

BLOCKCHAIN_URL = 'http://127.0.0.1:7545'
CONTRACT_JSON_PATH = os.path.join(settings.BASE_DIR, 'EVoting.json')
CONTRACT_ADDRESS_PATH = os.path.join(settings.BASE_DIR, 'contract_address.json')
DATA_FILE_PATH = os.path.join(settings.BASE_DIR, 'EVotingApp', 'static', 'data.txt')


def _load_contract_artifact():
    with open(CONTRACT_JSON_PATH) as file:
        return json.load(file)


def get_saved_contract_address():
    if not os.path.exists(CONTRACT_ADDRESS_PATH):
        return None
    with open(CONTRACT_ADDRESS_PATH) as file:
        return json.load(file).get('address')


def save_contract_address(address):
    with open(CONTRACT_ADDRESS_PATH, 'w') as file:
        json.dump({'address': address}, file)


def deploy_fresh_contract():
    artifact = _load_contract_artifact()
    web3 = Web3(HTTPProvider(BLOCKCHAIN_URL))
    if not web3.is_connected():
        raise ConnectionError(
            f'Cannot connect to Ganache at {BLOCKCHAIN_URL}. Start Ganache on port 7545.'
        )

    account = web3.eth.accounts[0]
    contract_factory = web3.eth.contract(abi=artifact['abi'], bytecode=artifact['bytecode'])
    tx_hash = contract_factory.constructor().transact({'from': account})
    receipt = web3.eth.wait_for_transaction_receipt(tx_hash)
    address = web3.to_checksum_address(receipt.contractAddress)
    save_contract_address(address)
    print(f'Fresh voting contract deployed at {address}')
    return address


def reset_session():
    os.makedirs(os.path.dirname(DATA_FILE_PATH), exist_ok=True)
    with open(DATA_FILE_PATH, 'w') as file:
        file.write('')

    try:
        deploy_fresh_contract()
    except Exception as error:
        print(f'Warning: could not reset blockchain session: {error}')
