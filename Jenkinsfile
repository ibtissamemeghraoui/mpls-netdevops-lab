pipeline {
    agent any
    options { disableConcurrentBuilds() }
    stages {
        stage('Preparer') {
            steps {
                sh 'python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt'
            }
        }
        stage('Creer le lab') {
            steps {
                sh 'for m in mpls_router mpls_iptunnel vrf; do sudo -n modprobe $m; done'
                sh 'cd semaine4 && sudo -n containerlab deploy -t lab.clab.yml --reconfigure'
            }
        }
        stage('Configurer') {
            steps {
                sh 'cd automation && mkdir -p generated && sudo -n ../.venv/bin/python -B deploy.py'
            }
        }
        stage('Tester') {
            steps {
                sh 'sudo -n .venv/bin/python -B -m pytest -p no:cacheprovider tests -v'
            }
        }
    }
}
