# {
#   "userId": "thunderpurtz",
#   "userSecret": "bf7b3d3d-f581-40da-aa24-0a3c9867ceec"
# }

# {
#   "redirectURI": "https://app.snaptrade.com/snapTrade/redeemToken?token=kgTCL0%2B8RTffyuia232ed%2BuDg%2BVw/JbnqE9dSZ%2BGRmwb5jeH0fAGXIBGBtuifZsd//d589xQkdAijZQl%2BJ0%2B4XTHVCVPM7XH8DmxdTk%3D&clientId=MASON-QIAN-INC-TEST-LTPBE&connectionPortalVersion=v4&sessionId=b358bac0-45b2-448c-aa24-5477da6534af",
#   "sessionId": "b358bac0-45b2-448c-aa24-5477da6534af"
# }

import os
SNAPTRADE_CONSUMER_KEY = os.environ.get("SNAPTRADE_API_KEY")
SNAPTRADE_CLIENT_ID = "MASON-QIAN-INC-TEST-LTPBE"

from snaptrade_client import SnapTrade

class SnapTradeWrapper:
    def __init__(self, user_id: str, user_secret: str):
        self.client = SnapTrade(
            consumer_key=SNAPTRADE_CONSUMER_KEY,
            client_id=SNAPTRADE_CLIENT_ID,
        )
        self.user_id = user_id
        self.user_secret = user_secret

    def get_accounts(self) -> list[dict]:
        accounts = self.client.account_information.list_user_accounts(
            user_id=self.user_id,
            user_secret=self.user_secret
        ).body
        return accounts

    def get_account_positions(self, account_id):
        account_positions = self.client.account_information.get_user_account_positions(
            account_id=account_id,
            user_id=self.user_id,
            user_secret=self.user_secret
        ).body
        return account_positions
        

def get_snaptrade_client(user_id: str, user_secret: str):
    return SnapTradeWrapper(user_id, user_secret)




# def main():
#     user_id = "thunderpurtz"
#     user_secret = "bf7b3d3d-f581-40da-aa24-0a3c9867ceec"

#     response = snaptrade.account_information.list_user_accounts(
#         user_id=user_id,
#         user_secret=user_secret
#     )

#     #get body and id
#     print(response.body)

#     id = response.body[0]["id"]

#     account = snaptrade.account_information.get_user_holdings(
#         account_id=id,
#         user_id=user_id,
#         user_secret=user_secret
#     )

#     print(account.body)

# main()