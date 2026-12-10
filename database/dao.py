from database.DB_connect import DBConnect
from model.magazzino import Magazzino


class DAO:
    """
    Implementare tutte le funzioni necessarie a interrogare il database.
    """

    @staticmethod
    def read_magazzini(anno):
        conn = DBConnect.get_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute("""SELECT DISTINCT m.*
                                  FROM magazzino m, rotta r 
                                  WHERE (m.id=r.id_magazzino1 or m.id=r.id_magazzino2)
                                  AND r.anno <= %s""", (anno,))
                result = {}
                for row in cursor:
                    magazzino = Magazzino(**row)
                    result[magazzino.id] = magazzino
                return result
            finally:
                cursor.close()
        finally:
            conn.close()

    @staticmethod
    def read_rotte_valide(anno):
        conn = DBConnect.get_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            try:
                cursor.execute("""SELECT 
                                            LEAST(r.id_magazzino1, r.id_magazzino2) AS id_m1,
                                            GREATEST(r.id_magazzino1, r.id_magazzino2) AS id_m2,
                                            r.distanza,
                                            r.tipo_strada
                                                                                    
                                  FROM rotta r
                                  WHERE r.anno <= %s""", (anno,))
                result = []
                for row in cursor:
                    result.append(row)
                return result
            finally:
                cursor.close()
        finally:
            conn.close()

