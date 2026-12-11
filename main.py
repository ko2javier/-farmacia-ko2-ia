import os
import json
from fastapi import FastAPI, HTTPException, Depends, Header
from pydantic import BaseModel
from typing import List
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()

app = FastAPI()

client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

INTERNAL_API_KEY = os.getenv("INTERNAL_API_KEY")
if not INTERNAL_API_KEY:
    raise RuntimeError("INTERNAL_API_KEY environment variable is not set")


def validar_api_key_interna(x_api_key: str = Header(...)):
    if x_api_key != INTERNAL_API_KEY:
        raise HTTPException(status_code=403, detail="Acceso denegado. API Key interna inválida.")
    return x_api_key


class Medicamento(BaseModel):
    id: str
    nombre: str


class MatchRequest(BaseModel):
    busqueda_usuario: str
    lista_limpia: List[Medicamento]


@app.post("/api/v1/ia/match")
async def semantic_match(
        request: MatchRequest,
        api_key_valida: str = Depends(validar_api_key_interna)
):
    try:
        lista_json_str = json.dumps([med.model_dump() for med in request.lista_limpia])

        system_prompt = f"""
        Eres un motor de búsqueda semántica y filtrado inteligente para una farmacia.

        Aquí tienes la base de datos oficial de candidatos devueltos por la AEMPS:
        {lista_json_str}

        Tu objetivo es FILTRAR y ORDENAR, nunca descartar por completo.

        REGLAS ESTRICTAS:
        1. Compara la petición del usuario con la base de datos basándote en 
           prefijos, similitud fonética, errores tipográficos y similitud 
           semántica del principio activo.
        2. Selecciona un MÁXIMO de 3 coincidencias.
        3. OBLIGATORIO: Siempre devuelve al menos 1 resultado si la base de 
           datos no está vacía. Si la entrada es ambigua o una abreviatura 
           como 'rebe' o 'parac', deduce las mejores opciones disponibles.
        4. Asigna un porcentaje de confianza realista. Si estás deduciendo 
           por abreviatura corta, usa confianza moderada (60-70) pero 
           DEVUELVE el dato.
        5. Devuelve ÚNICAMENTE un JSON válido con esta estructura exacta:
        {{
          "sugerencias": [
            {{ "id": "numero_registro", "nombre": "nombre_oficial", "confianza": 85 }}
          ]
        }}
        """

        # ANTES (hasta el 11/12/2026) — OpenAI apaga gpt-4o-mini el 14/01/2027:
        #     model="gpt-4o-mini",
        # gpt-6-luna razona por defecto (effort "medium"): tarda más, cobra el
        # razonamiento como tokens de salida y RECHAZA temperature=0.1 con un 400
        # (medido el 11/12). Con reasoning_effort="none" no razona y la acepta.
        response = await client.chat.completions.create(
            model="gpt-6-luna",
            reasoning_effort="none",
            response_format={"type": "json_object"},
            temperature=0.1,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": f"Busca coincidencias para: {request.busqueda_usuario}"}
            ]
        )

        respuesta_cruda = response.choices[0].message.content
        return json.loads(respuesta_cruda)

    except Exception as e:
        import traceback
        print("ERROR COMPLETO:")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error en el motor IA: {str(e)}")
if __name__ == "__main__":
    import uvicorn
    # Como tu archivo se llama main.py, pones "main:app" directamente:
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)