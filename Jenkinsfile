// Jenkins pipeline for the Counter app:
// Build -> Test -> Smoke -> Push to Docker Hub -> Deploy.
// Needs: a Jenkins agent with Docker, and a Docker Hub credential
// stored in Jenkins with the ID "dockerhub" (username + access token).
pipeline {
    agent any
    environment {
        IMAGE = "counter-app:${env.BUILD_NUMBER}"
        REGISTRY_IMAGE = "your-dockerhub-user/counter-app:${env.BUILD_NUMBER}"
    }
    stages {
        stage('Build') {
            steps {
                sh 'docker build -t ${IMAGE} .'
            }
        }
        stage('Test') {
            steps {
                sh 'cd app && python -m unittest test_app.py -v'
            }
        }
        stage('Smoke') {
            steps {
                sh '''
                    docker run -d --name counter-smoke -p 18080:8080 ${IMAGE}
                    sleep 3
                    curl -f http://127.0.0.1:18080/health
                    curl -f http://127.0.0.1:18080/ | grep -q "Visits:"
                '''
            }
            post {
                always {
                    sh 'docker stop counter-smoke || true'
                    sh 'docker rm counter-smoke || true'
                }
            }
        }
        stage('Push to Docker Hub') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub', usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                    sh '''
                        echo "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin
                        docker tag ${IMAGE} ${REGISTRY_IMAGE}
                        docker push ${REGISTRY_IMAGE}
                    '''
                }
            }
        }
        stage('Deploy') {
            steps {
                sh 'docker compose up -d --build'
                sh 'curl -f http://127.0.0.1:8080/health'
            }
        }
    }
    post {
        success {
            echo 'Counter is live at http://localhost:8080/'
        }
    }
}
