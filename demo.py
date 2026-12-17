import json
from governance.sample import sample_system


def main():
    system, tokens = sample_system()
    # Create a backup and train the model.
    system.create_backup()
    print('Eligible and de-identified training records:', system.train())
    print('Recommendation:', system.recommend('user-00'))
    print('Training record example:', json.dumps(system._training[0]))
    # Request a copy of personal data.
    access = system.rights.submit('user-00', tokens['user-00'], 'access')
    print('Access response:', access['request']['status'])
    print('Access data (synthetic):', json.dumps(access['result'], indent=2))
    # Delete a user and process pending tasks.
    erasure = system.rights.submit('user-00', tokens['user-00'], 'erasure')
    print('Erasure:', erasure['request']['status'], erasure['result'])
    system.run_maintenance()
    print('Erasure final status:', system.rights.requests[erasure['request']['request_id']]['status'])
    print('Remaining copies:', system.locate('user-00'))
    # Block training for another user.
    objection = system.rights.submit('user-12', tokens['user-12'], 'objection')
    system.run_maintenance()
    print('Objection:', system.rights.requests[objection['request']['request_id']]['status'])
    print('Eligible training rows after requests:', len(system._training))


if __name__ == '__main__':
    main()
