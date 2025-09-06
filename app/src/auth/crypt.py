from cryptography.fernet import Fernet, MultiFernet


class CryptorConfig:
    def __init__(self, private_first_key='wqFZ1mENKUyMSkyG4yT7szDdAKkXZ6Gf8xpGrW6hyg8=',
                 private_second_key='8D5RIpdUSDLFPYddc4Osk8WP1HMJf5J9Aem1ceXhoa4='):
        self.private_first_key = private_first_key
        self.private_second_key = private_second_key
        key_st = Fernet(self.private_first_key.encode())
        key_nd = Fernet(self.private_second_key.encode())
        self.fernet = MultiFernet([key_st, key_nd])

    def encrypt(self, data: str):
        return self.fernet.encrypt(data.encode()).decode()

    def decrypt(self, token):
        return self.fernet.decrypt(token).decode()

if __name__ == '__main__':
    # encode = CryptorConfig().encrypt('mongodb://evoai_chat_user:Evoaichat123@172.31.2.17:32017/evoai_chat')
    encode = CryptorConfig().encrypt('http://dev_milvus:AAAbbb123456789dev2@172.31.2.17:30030')
    print(encode)