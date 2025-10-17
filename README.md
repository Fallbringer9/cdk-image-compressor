# CDK Image Compressor

Ce projet a été réalisé dans le cadre de mon apprentissage du développement cloud avec **AWS CDK**.  
L’objectif était de concevoir une infrastructure simple, fonctionnelle et déployée entièrement dans le **Free Tier AWS**, afin de comprendre comment les services interagissent entre eux au sein d’une architecture cloud.

---

## Objectif

Mettre en place un microservice capable de :
- recevoir une image encodée en base64 via une requête HTTP POST ;
- la décoder, la compresser grâce à **Pillow** ;
- et stocker l’image compressée dans un bucket **Amazon S3** sécurisé.

Ce projet m’a permis d’apprendre à automatiser une architecture complète à l’aide de **l’Infrastructure as Code** via AWS CDK.

---

## Stack AWS utilisée

- **AWS CDK (Python)** : définition et déploiement de toute l’infrastructure.
- **AWS Lambda (Python 3.11)** : fonction principale qui gère la compression des images.
- **Amazon S3** : stockage chiffré, versionné et privé des images compressées.
- **API Gateway** : endpoint REST public `/compress` pour recevoir les requêtes.
- **IAM** : configuration des permissions minimales (least privilege) pour Lambda.
- **CloudWatch Logs** : suivi des exécutions et des erreurs Lambda.
- **Docker** : utilisé par CDK pour packager la Lambda et ses dépendances dans un environnement compatible AWS.

---

## Fonctionnement

1. Une image encodée en base64 est envoyée à l’API via une requête POST.
2. L’API Gateway transmet la requête à la fonction **Lambda**.
3. La Lambda décode l’image, la compresse avec Pillow (JPEG/PNG optimisé, fallback en WEBP).
4. L’image compressée est stockée dans le dossier `compressed/` du bucket S3.
5. Une réponse JSON contenant les informations de compression est renvoyée.

---

## Exemple de réponse

```json
{
  "message": "compressed",
  "bucket": "cdkimagecompressorstack-imagestorageXXXX",
  "key": "compressed/test.jpg",
  "original_size": 68734,
  "compressed_size": 57395,
  "ratio": 0.165,
  "format": "image/jpeg"
}