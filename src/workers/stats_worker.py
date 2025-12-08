import time
from multiprocessing import Process, Queue
from typing import List, Dict, Any, Tuple

def compute_stats(vehicles: List[Dict[str, Any]], out_queue: Queue) -> None:
    """
    Fonction exécutée dans un processus SÉPARÉ (Child Process).
    
    Objectif : Effectuer un calcul potentiellement lourd (statistiques, I/O, logs)
    sans bloquer le thread principal de la simulation (Main Loop).
    """
    # 1. Simulation d'un délai de traitement (ex: écriture disque, calcul complexe)
    # Si on faisait ce time.sleep(0.2) dans le thread principal, 
    # la simulation se figerait visiblement. Ici, c'est transparent.
    time.sleep(0.2)
    
    # 2. Calcul réel (exemple simple : comptage et moyenne de vitesse)
    count = len(vehicles)
    avg_speed = 0.0
    if count > 0:
        # On suppose que 's' est la vitesse dans le dict véhicule
        total_speed = sum(float(v.get('s', 0)) for v in vehicles)
        avg_speed = total_speed / count
        
    result = {
        "count": count,
        "avg_speed": round(avg_speed, 2),
        "timestamp": time.time(),
        "status": "processed_in_background"
    }
    
    # 3. Envoi du résultat au processus parent via la Queue partagée
    out_queue.put(result)

def start_stats_process(vehicles: List[Dict[str, Any]]) -> Tuple[Process, Queue]:
    """
    Lance le calcul de statistiques en arrière-plan.
    
    Retourne :
      - p : l'objet Process (pour vérifier s'il est vivant avec p.is_alive())
      - q : la Queue (pour récupérer le résultat avec q.get())
    """
    # Création d'une file de communication sécurisée entre processus
    q = Queue()
    
    # Création du processus.
    # target = la fonction à exécuter
    # args   = les données à passer (ici la liste des véhicules, qui sera copiée/pickled)
    p = Process(target=compute_stats, args=(vehicles, q))
    
    # Démarrage effectif du processus (appel système fork/spawn)
    p.start()
    
    return p, q
