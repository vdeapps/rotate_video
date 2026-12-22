# Script de Rotation Vidéo

Ce script pivote une vidéo de -90°, +90°, 180° ou 270°. La rotation est appliquée aux pixels, l'audio est conservé autant que possible, et le fichier de sortie est nommé automatiquement.

## Prérequis

- Python 3.11 ou supérieur
- ffmpeg et ffprobe installés sur le système

### Installation des dépendances

Le script utilise uniquement la bibliothèque standard de Python. Aucun paquet pip n'est requis.

```bash
# Aucune installation de packages Python nécessaire
```

### Installation de ffmpeg

```bash
# Ubuntu/Debian
sudo apt update
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows
# Télécharger depuis https://ffmpeg.org/download.html
```

## Utilisation

### Syntaxe de base

```bash
python3 rotate_video.py <fichier_vidéo> <angle>
```

### Arguments

- `fichier_vidéo`: Chemin vers le fichier vidéo à pivoter
- `angle`: Angle de rotation (`-90`, `90`, `180` ou `270` degrés)

### Options

- `-o, --output`: Spécifier le nom du fichier de sortie (optionnel)
- `-f, --force`: Remplacer le fichier de sortie s'il existe déjà

## Exemples

```bash
# Rotation de 90° (sens horaire)
python3 rotate_video.py video.mp4 90

# Rotation de -90° (sens antihoraire)
python3 rotate_video.py video.mp4 -90

# Rotation de 180°
python3 rotate_video.py video.mp4 180

# Équivalent de -90°
python3 rotate_video.py video.mp4 270

# Spécifier le nom de sortie
python3 rotate_video.py video.mp4 90 --output ma_video_rotated.mp4

# Remplacer un fichier existant sans confirmation
python3 rotate_video.py video.mp4 90 --force
```

## Comportement

- Le script génère automatiquement un nom de fichier avec un suffixe indiquant l'angle de rotation
- ffmpeg applique d'abord l'orientation d'affichage déjà présente dans le fichier, puis la rotation demandée
- La vidéo est réencodée avec un encodeur proche du codec source et un réglage de qualité élevé
- L'audio est copié sans réencodage lorsque le conteneur de sortie le permet
- Si le fichier de sortie existe déjà, le script demande confirmation, sauf avec `--force`
- Hors terminal interactif, un fichier de sortie déjà présent provoque une erreur, sauf avec `--force`

## Exemples de noms de fichiers générés

- `video.mp4` → `video_rotated_+90.mp4` (rotation +90°)
- `video.mp4` → `video_rotated_-90.mp4` (rotation -90° ou 270°)
- `video.mp4` → `video_rotated_180.mp4` (rotation 180°)

## Formats supportés

Tous les formats supportés par ffmpeg sont acceptés (MP4, AVI, MOV, MKV, etc.).

## Tests

```bash
python3 -m unittest discover -s tests -v
```
