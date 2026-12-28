"""Use the authenticated participant's saved key in interactive benchmark runs."""
from contextlib import closing
from getpass import getpass
import sqlite3

import server


def benchmark_key():
    email=input('Chhal account email: ').strip().casefold()
    password=getpass('Chhal password (hidden): ')
    try:
        with closing(server.connect()) as db:
            req=server.Request(db,'')
            user=req.one('select * from users where email=? and deleted is null',email)
            server.verify(user,password)
            req.email=email
            return req.account_key()
    except server.Problem as error:
        raise SystemExit(str(error)) from None
    except sqlite3.Error:
        raise SystemExit('Start Chhal and save your personal key in Account settings first.') from None


if __name__=='__main__':
    print('Open Account settings > AI providers > Groq in the local app to save or test your key.')
