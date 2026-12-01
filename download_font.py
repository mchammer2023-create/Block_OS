import urllib.request
url = 'https://github.com/google/fonts/raw/main/ofl/pressstart2p/PressStart2P-Regular.ttf'
urllib.request.urlretrieve(url, 'C:/ai/projects/blockos/branding/fonts/PressStart2P-Regular.ttf')
print('Downloaded successfully')