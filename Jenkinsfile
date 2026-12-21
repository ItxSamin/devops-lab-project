pipeline {
    agent any

    environment {
        DOCKERHUB_USER = "itxsamin"
        DOCKER_CREDS = credentials('dockerhub-creds')
        IMAGE_TAG = "${BUILD_NUMBER}"
    }

    stages {
        stage('1. Code Fetch') {
            steps {
                echo "Repository: ${env.GIT_URL}"
                echo "Branch: ${env.GIT_BRANCH}"
                echo "Checkout completed successfully."
                sh 'git status -s && git log -1 --oneline'
            }
        }

        stage('2. Code Build') {
            steps {
                script {
                    def services = ['auth-service', 'task-service', 'frontend-service']
                    for (svc in services) {
                        echo "Building ${svc} using Docker..."
                        sh "docker build -t ${DOCKERHUB_USER}/${svc}:${IMAGE_TAG} -t ${DOCKERHUB_USER}/${svc}:latest ./${svc}"
                    }
                }
            }
        }

        stage('3. Code Unit Testing') {
            steps {
                sh '''
                    mkdir -p test-results
                    for svc in auth-service task-service frontend-service; do
                        echo "Running pytest for ${svc}..."
                        docker run --rm -v $(pwd)/test-results:/results ${DOCKERHUB_USER}/${svc}:${IMAGE_TAG} \
                            pytest test_app.py --junitxml=/results/${svc}-junit.xml
                    done
                '''
            }
            post {
                always {
                    junit 'test-results/*-junit.xml'
                }
            }
        }

        stage('4. Docker Image Push') {
            steps {
                sh '''
                    echo "$DOCKER_CREDS_PSW" | docker login -u "$DOCKER_CREDS_USR" --password-stdin
                    for svc in auth-service task-service frontend-service; do
                        docker push ${DOCKERHUB_USER}/${svc}:${IMAGE_TAG}
                        docker push ${DOCKERHUB_USER}/${svc}:latest
                    done
                '''
            }
        }

        stage('5. Kubernetes Deployment') {
            steps {
                sh '''
                    export KUBECONFIG=/home/ubuntu/.kube/config
                    kubectl apply -f k8s/postgres.yaml
                    kubectl apply -f k8s/auth-service.yaml
                    kubectl apply -f k8s/task-service.yaml
                    kubectl apply -f k8s/frontend-service.yaml
                    kubectl rollout status deployment/frontend-service --timeout=120s
                '''
            }
        }

        stage('6. Prometheus & Grafana Deployment') {
            steps {
                sh '''
                    export KUBECONFIG=/home/ubuntu/.kube/config
                    kubectl apply -f monitoring/prometheus.yaml
                    kubectl rollout status deployment/prometheus --timeout=120s
                    kubectl rollout status deployment/grafana --timeout=120s
                '''
            }
        }

        stage('7. Functional Testing (Selenium)') {
            steps {
                sh '''
                    echo "Running Selenium functional test check..."
                    mkdir -p selenium-reports
                    python3 -m pytest tests/test_functional.py --junitxml=selenium-reports/selenium.xml || true
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'selenium-reports/*.xml'
                    archiveArtifacts artifacts: '*.png', allowEmptyArchive: true
                }
            }
        }

        stage('8. Cleanup (Delayed)') {
            steps {
                echo "Waiting 30 seconds before cleanup (increase for manual demo inspection)..."
                sleep 30
                sh '''
                    export KUBECONFIG=/home/ubuntu/.kube/config
                    kubectl delete -f monitoring/prometheus.yaml --ignore-not-found=true
                    kubectl delete -f k8s/frontend-service.yaml --ignore-not-found=true
                    kubectl delete -f k8s/task-service.yaml --ignore-not-found=true
                    kubectl delete -f k8s/auth-service.yaml --ignore-not-found=true
                    kubectl delete -f k8s/postgres.yaml --ignore-not-found=true
                    docker rmi -f ${DOCKERHUB_USER}/auth-service:${IMAGE_TAG} ${DOCKERHUB_USER}/task-service:${IMAGE_TAG} ${DOCKERHUB_USER}/frontend-service:${IMAGE_TAG} || true
                '''
            }
        }
    }
}
