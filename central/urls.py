"""
URL configuration for central project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
"""

from django.contrib import admin
from django.urls import path

from .views import (
    dashboard,
    clientes,
    novo_cliente,
    editar_cliente,
)


urlpatterns = [

    path(
        '',
        dashboard,
        name='dashboard'
    ),

    path(
        'clientes/',
        clientes,
        name='clientes'
    ),

    path(
        'clientes/novo/',
        novo_cliente,
        name='novo_cliente'
    ),

    path(
        'clientes/<int:id>/editar/',
        editar_cliente,
        name='editar_cliente'
    ),

    path(
        'admin/',
        admin.site.urls
    ),
]