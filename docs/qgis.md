# QGIS

QGIS é um software de Sistema de Informação Geográfica (SIG ou GIS).

## Coordenadas

Alguns arquivos a serem abertos no QGIS (para formar camadas no mapa)
não especificam em seus metadados qual CRS (Coordinate Reference System)
deve ser usado. Mas sabendo qual ele é, pode-se selecionar um CRS no projeto
para forçar o uso desse sistema para os sem identificação.
No caso dos dados de Curitiba do IPPUC, usa-se:
```
Menu -> Project -> Properties -> CRS -> Predefined Coordinate Reference System
-> Universal Transverse Mercator (UTM) -> EPSG:31982 - SIRGAS 2000 / UTM zone 22S
-> Apply -> OK
```

`EPSG` é um identificador universal para CRS, sendo `EPSG:31982` referente à
combinação específica do datum `SIRGAS 2000` (adotado oficialmente nos países
da América Latina) com a zona `22S` da projeção `UTM`.

O motivo de se utilizar um datum local em vez de um global
(como o `EPSG:3857`, amplamente adotado por sistemas como o Google Maps e
OpenStreetMap) é para diminuir distorções/imprecisões, já que modelam melhor
uma região específica do globo.

## OpenStreetMap
Criar uma camada com o OpenStreetMap:
```
Browser -> XYZ Tiles -> OpenStreetMap
```

## Abrir shapefile

Para criar uma camada a partir de um shapefile, arrasta-se um arquivo .shp (shape)
para o QGIS.
Este arquivo deve estar na mesma pasta que os outros arquivos complementares:
- .shx (shape index)
- .dbf (dBase file)

Em alguns casos pode haver outros arquivos auxiliares, como:
- .sbn (spatial binary)
- .sbx (spatial binary extension)
- .prj (projection)

Esses arquivos juntos compõem a estrutura de um shapefile.

Arquivos .gpkg (GeoPackage) também podem ser abertos, sendo um formato mais
recente e mais completo em relação aos shapefiles.

### Exemplo de shapefile do IPPUC
Baixar zip com o shapefile de arruamento em
https://ippuc.org.br/geodownloads/geo.htm:
```
SHAPEFILE -> ARRUAMENTO -> Arruamento/Quadras -> SIRGAS
```

## Abrir imagem TIFF
Imagens TIFF (.tif) podem ser abertas e posicionadas automaticamente no local
correto do mapa, como uma camada.
Para isso, elas devem conter metadados de georreferenciamento (no padrão GeoTIFF),
ou então devem estar na mesma pasta do .tfw correspondente. Um arquivo .tfw é um
arquivo de texto World File para imagens TIFF, contendo as informações de
georreferenciamento.

## Customizar camadas

Cor e transparência:
```
Layers -> <layer> -> botão direito -> Styles -> Edit Symbol
```

Labels:
```
Layers -> <layer> -> botão direito -> Properties -> Labels -> Single Labels
```

Para alterar a ordem das camadas, basta arrastá-las para cima ou para baixo na
lista de Layers.

## Referências
- [Sirgas2000 - Sirgas](https://sirgas.ipgh.org/pt/realizacoes/sirgas2000/)
- [Coordinate Reference Systems - QGIS Documentation](https://docs.qgis.org/3.44/en/docs/gentle_gis_introduction/coordinate_reference_systems.html)
- [Spatial Reference System - Wikipedia](https://en.wikipedia.org/wiki/Spatial_reference_system)
- [Universal Transverse Mercator - Wikipedia](https://en.wikipedia.org/wiki/Universal_Transverse_Mercator_coordinate_system)
- [Datum - Wikipedia](https://pt.wikipedia.org/wiki/Datum)
- [EPSG Geodetic Parameter Dataset - Wikipedia](https://en.wikipedia.org/wiki/EPSG_Geodetic_Parameter_Dataset)
- [Shapefile - Wikipedia](https://en.wikipedia.org/wiki/Shapefile)
- [World file - Wikipedia](https://en.wikipedia.org/wiki/World_file)
- [GeoTIFF - Wikipedia](https://en.wikipedia.org/wiki/GeoTIFF)
