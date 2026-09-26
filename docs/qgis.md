# QGIS

QGIS é um software de sistema de informação geográfica (SIG ou GIS).

## OpenStreetMap
```
Browser -> XYZ Tiles -> OpenStreetMap
```

## Coordenadas
Para ajustar as coordenadas, seleciona-se um Coordinate Reference System (CRS):
```
Menu -> Project -> Properties -> CRS -> EPSG: 31982 - SIRGAS 2000 / UTM zone 22S
-> Apply -> OK
```

## Abrir shapefile

Para criar uma camada a partir de um shapefile, arrasta-se o arquivo .shp (shape)
para o QGIS.
Este arquivo deve estar na mesma pasta que os outros arquivos complementares:
- .shx (shape index)
- .dbf (dBase file)

Em alguns casos pode haver outros arquivos auxiliares, como:
- .sbn (spatial binary)
- .sbx (spatial binary extension)
- .prj (projection)

Esses arquivos juntos compõem a estrutura de um shapefile.

### Exemplo de shapefile do IPPUC
Baixar zip com o shapefile de arruamento:
```
https://ippuc.org.br/geodownloads/geo.htm -> SHAPEFILE -> ARRUAMENTO
-> Arruamento/Quadras -> SIRGAS
```

## Abrir imagem
Imagens TIFF (.tif) também podem ser abertas e posicionadas no local correto
do mapa, desde que estejam na mesma pasta que o .tfw correspondente.
Um arquivo .tfw é um arquivo de texto World File para imagens TIFF, contendo
as informações geográficas.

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

## Links
- [Shapefile - Wikipedia](https://en.wikipedia.org/wiki/Shapefile)
- [World file - Wikipedia](https://en.wikipedia.org/wiki/World_file)
- [Spatial reference system - Wikipedia](https://en.wikipedia.org/wiki/Spatial_reference_system)
