from django.db.models import *
from django.db import transaction
from dev_sistema_escolar_api.serializers import EventoSerializer
from dev_sistema_escolar_api.models import EventosAcademicos
from django.shortcuts import get_object_or_404
from rest_framework import permissions
from rest_framework import generics
from rest_framework import status
from rest_framework.response import Response
import json

class EventosAll(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    
    def get(self, request, *args, **kwargs):
        eventos = EventosAcademicos.objects.all().order_by("fecha_realizacion")
        lista = EventoSerializer(eventos, many=True).data

        lista_filtrada = []

        roles = request.user.groups.values_list('name', flat=True)
        admin = "administrador" in roles
        maestro = "maestro" in roles
        alumno = "alumno" in roles
        
        for evento in lista:
            publico = []
            if isinstance(evento, dict) and "publico_objetivo_json" in evento and evento["publico_objetivo_json"]:
                try:
                    publico = json.loads(evento["publico_objetivo_json"])
                except Exception:
                    publico = []

            evento["publico_objetivo"] = publico

            # Para mostrar la lista de eventos al usario según su rol
            if admin:
                lista_filtrada.append(evento)
            elif maestro:
                if "Profesores" in publico or "Público general" in publico:
                    lista_filtrada.append(evento)
            elif alumno:
                if "Estudiantes" in publico or "Público general" in publico:
                    lista_filtrada.append(evento)
        
        return Response(lista_filtrada, 200)

class EventosView(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    # Obtener evento por ID
    def get(self, request, *args, **kwargs):
        evento = get_object_or_404(EventosAcademicos, id = request.GET.get("id"))
        evento_data = EventoSerializer(evento, many=False).data
        
        if "publico_objetivo_json" in evento_data and evento_data["publico_objetivo_json"]:
            try:
                evento_data["publico_objetivo"] = json.loads(evento_data["publico_objetivo_json"])
            except Exception:
                evento_data["publico_objetivo"] = []
                
        return Response(evento_data, 200)

    # Registrar nuevo evento
    @transaction.atomic
    def post(self, request, *args, **kwargs):        
        user_registra = request.user
        publico_objetivo_list = request.data.get("publico_objetivo", [])

        evento = EventosAcademicos.objects.create(
            user_registra=user_registra,
            nombre_evento=request.data["nombre_evento"],
            tipo_evento=request.data["tipo_evento"],
            fecha_realizacion=request.data["fecha_realizacion"],
            hora_inicio=request.data["hora_inicio"],
            hora_final=request.data["hora_final"],
            lugar=request.data["lugar"],
            publico_objetivo_json=json.dumps(publico_objetivo_list),
            programa_educativo=request.data.get("programa_educativo", ""),
            responsable_evento=request.data["responsable_evento"],
            descripcion_breve=request.data["descripcion_breve"],
            cupo_maximo=request.data["cupo_maximo"]
        )
        evento.save()
        
        return Response({"message": "Evento creado exitosamente", "id": evento.id}, 201)

    # Actualizar evento
    @transaction.atomic
    def put(self, request, *args, **kwargs):
        evento = get_object_or_404(EventosAcademicos, id=request.data["id"])
        
        evento.nombre_evento = request.data["nombre_evento"]
        evento.tipo_evento = request.data["tipo_evento"]
        evento.fecha_realizacion = request.data["fecha_realizacion"]
        evento.hora_inicio = request.data["hora_inicio"]
        evento.hora_final = request.data["hora_final"]
        evento.lugar = request.data["lugar"]
        
        publico_objetivo_list = request.data.get("publico_objetivo", [])
        evento.publico_objetivo_json = json.dumps(publico_objetivo_list)
        
        evento.programa_educativo = request.data.get("programa_educativo", "")
        evento.responsable_evento = request.data["responsable_evento"]
        evento.descripcion_breve = request.data["descripcion_breve"]
        evento.cupo_maximo = request.data["cupo_maximo"]
        
        evento.save()
        
        return Response({"message": "Evento actualizado exitosamente"}, 200)

    # Eliminar evento
    @transaction.atomic
    def delete(self, request, *args, **kwargs):        
        evento = get_object_or_404(EventosAcademicos, id=request.GET.get("id"))
        try:
            evento.delete()
            return Response({"message": "Evento eliminado correctamente"}, 200)
        except Exception as e:
            return Response({"message": "Error al eliminar: " + str(e)}, 400)
        

class TotalEventos(generics.CreateAPIView):
    permission_classes = (permissions.IsAuthenticated,)
    
    def get(self, request, *args, **kwargs):
        #Total de eventos por tipo
        total_eventos = EventosAcademicos.objects.values_list('tipo_evento', flat=True)
        
        # Diccionario para hacer el conteo
        conteo = {}
        
        for tipo in total_eventos:
            if tipo in conteo:
                conteo[tipo] += 1
            else:
                conteo[tipo] = 1
        
        labels = []
        data = []
        
        for nombre_tipo, cantidad in conteo.items():
            labels.append(nombre_tipo)
            data.append(cantidad)
            
        return Response({"labels": labels, "data": data}, 200)