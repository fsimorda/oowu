### Local LLM - ollama + open web ui in docker/podman for nvidia GPU
#### How to run?
basic setup would be: 
 ```git clone```
 ```docker-compose up```
#### configuration
- If needed you can change ports or downloaded models.
- My setup has 16GB VRAM so there is the context limit.
- Also location of drivers could differ by distribution, i use Alpine Linux on my server. It needed to compile nvidia driver from source because of musl.
