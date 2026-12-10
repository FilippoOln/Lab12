import networkx as nx

from database.dao import DAO
import matplotlib.pyplot as plt
import copy
from networkx.exception import NetworkXNoPath

class Model:
    def __init__(self):
        """Definire le strutture dati utili"""

        self._nodes = None
        self._edges = None
        self.G = nx.Graph()

    def build_weighted_graph(self, year: int):
        """
        Costruisce il grafo pesato dei magazzini considerando solo le rotte con campo `anno` <= year passato
        come argomento.
        Il peso del grafo è dato dal prodotto "distanza * fattore_strada"
        """
        # pulisco il grafo
        self.G.clear()

        self._nodes = DAO.read_magazzini(year) # dizionario con tutti i magazzini che rispettan il vincolo sull'anno
        # Aggiungo i nodi (oggetti di tipo Magazzino) al grafo
        for magazzino in self._nodes.values():
            self.G.add_node(magazzino)

        self._edges = DAO.read_rotte_valide(year) #lista delle rotte che rispettano il vincolo sull'anno

        for edge in self._edges:
            id_m1, id_m2 = edge["id_m1"], edge["id_m2"]
            magazzino1, magazzino2 = self._nodes[id_m1], self._nodes[id_m2]
            distanza, tipo_strada = float(edge["distanza"]), edge["tipo_strada"]
            fattore_strada = self.calcola_fattore_strada(tipo_strada)
            if fattore_strada is not None:
                weight = distanza * fattore_strada
                self.G.add_edge(magazzino1, magazzino2, weight = weight)

        pos = nx.circular_layout(self.G)
        nx.draw(self.G, pos, with_labels=True)
        plt.show()

    # Funzione che calcola il fattore da usare per il calcolo del peso dell'arco in base al tipo_strada
    def calcola_fattore_strada(self, tipo_strada):
        if tipo_strada == "autostrada":
            return 1
        elif tipo_strada == "statale":
            return 1.5
        elif tipo_strada == "sterrata":
            return 2
        else:
            return None


    def get_edges_weight_min_max(self):
        """
        Restituisce min e max peso degli archi nel grafo
        :return: il peso minimo degli archi nel grafo
        :return: il peso massimo degli archi nel grafo
        """

        if len(self.G.edges()) == 0:
            #Se Nessun arco presente nel grafo
            return None, None

        min_weight, max_weight = float('inf'), 0

        for edge in self.G.edges():
            mag1, mag2 = edge[0], edge[1]
            weight = self.G[mag1][mag2]["weight"]
            if weight < min_weight:
                min_weight = weight
            if weight > max_weight:
                max_weight = weight

        return min_weight, max_weight


    def count_edges_by_threshold(self, soglia):
        """
        Conta il numero di archi con peso < soglia e > soglia
        :param soglia: soglia da considerare nel conteggio degli archi
        :return minori: archi con peso < soglia
        :return maggiori: archi con peso > soglia
        """

        min_wieght, max_weight = self.get_edges_weight_min_max()

        minori, maggiori = 0, 0

        for edge in self.G.edges():
            mag1, mag2 = edge[0], edge[1]
            weight = self.G[mag1][mag2]["weight"]
            if weight < soglia:
                minori +=1
            elif weight > soglia:
                maggiori +=1

        return minori, maggiori



    """Implementare la parte di ricerca del cammino minimo"""

    def calcola_cammino_minimo_dijkstra(self, soglia):
        self._costo_minimo = float("inf")
        self._sequenza_migliore = []
        # creo un nuovo grafo identico al self.G creato ma che include solo gli archi che superano la soglia

        new_graph = nx.Graph()

        for magazzino in self.G.nodes:
            new_graph.add_node(magazzino)

        for edge in self.G.edges():
            peso = self.G[edge[0]][edge[1]]["weight"]
            if peso > soglia:
                new_graph.add_edge(edge[0], edge[1], weight = peso)

        nodes = [node for node in new_graph.nodes] #lista dei nodi del grafo (oggetti di tipo magazzino)


        for i in range(0, len(nodes)):
            # per tutti i nodi che stan nel grafo considero, a ogni iterazione considero il nodo
            # come la sorgente del path minimo che volgio calcolare
            source = nodes[i]
            # per ogni sorgente, voglio trovare il path minimo per tutte le possibili destinazioni nel grafo
            # (escludo quindi il nodo sorgente stesso dalla lista dei nodi destinazione)

            destinazioni = nodes[:i] + nodes[i+1:]
            # Per escludere cammini che includano 1 solo arco, tolgo dalla lista delle destinazioni
            # tutti i nodi direttamente collegati (cioè con 1 solo edge) al nodo sorgente
            for vicino in new_graph.neighbors(source):
                destinazioni.remove(vicino)

            for target in destinazioni:
                  # calcolo il path minimo dalla source al target con Dijkstra, se il path esiste
                  try:
                      costo, percorso = nx.single_source_dijkstra(new_graph, source, target, weight="weight")

                      if self.calcola_peso_cammino(percorso) < self._costo_minimo:
                          # ho trovato un nuovo cammino minimo valido
                          # (almeno 2 edge, costo minimo finora trovato, archi con peso che superano la soglia)
                          self._sequenza_migliore = copy.deepcopy(percorso)
                          self._costo_minimo = costo

                  except NetworkXNoPath: # Se il path non esiste, procedo col prossimo nodo destinazione
                      continue

        return self._costo_minimo, self._sequenza_migliore



    def calcola_cammino_minimo_ricorsivo(self, soglia):
        self._costo_minimo = float("inf")
        self._sequenza_migliore = []
        parziale = []
        self.ricorsione(parziale, self.G.nodes(), soglia)
        return self._costo_minimo, self._sequenza_migliore


    def ricorsione(self, parziale, nodes, soglia):

        if self.calcola_peso_cammino(parziale) < self._costo_minimo and len(parziale) >= 3:
            # ho trovato un nuovo cammino minimo valido (almeno 3 nodi, archi tutti con peso > soglia)
            self._costo_minimo = self.calcola_peso_cammino(parziale)
            self._sequenza_migliore = copy.deepcopy(parziale)

        for node in nodes:
            # se il nodo è gia nel parziale non va considerato;
            # se il costo corrente del path (parziale) che si ottiene aggiungen qsto nodo è >=
            # dell'attuale costo minimo ha senso abortire la ricorsione
            if node not in parziale and self.calcola_peso_cammino(parziale) < self._costo_minimo:

                # Se l'arco tra l'ultimo nodo aggiunto nel parziale e il nodo che sto tentando di aggiungere
                # ha peso <= soglia allora non è valido, quindi il nodo non va aggiunto al parziale
                if len(parziale) > 0 and self.G[parziale[-1]][node]["weight"] <= soglia:
                        continue

                parziale.append(node)
                #ricorro passando passando come parametro i vicini del nodo appena aggiunto
                self.ricorsione(parziale, self.G.neighbors(node), soglia)
                parziale.pop()


    def calcola_peso_cammino(self, cammino):
        peso = 0
        for i in range(len(cammino) - 1):
            peso += self.G[cammino[i]][cammino[i + 1]]["weight"]
        return peso
