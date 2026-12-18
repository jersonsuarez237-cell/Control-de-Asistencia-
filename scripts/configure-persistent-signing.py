from pathlib import Path
p=Path('app/build.gradle')
s=p.read_text(encoding='utf-8')
assert "android {" in s
config="""
    // Persistent signing when a private GitHub Actions secret is configured.
    // Do NOT commit the private keystore or signing.properties into the repository.
    signingConfigs {
        debug {
            if (System.getenv('CONTROL_SIGN_DIR')) {
                def keyDir = new File(System.getenv('CONTROL_SIGN_DIR'))
                def signingProperties = new Properties()
                new File(keyDir, 'signing.properties').withInputStream {
                    signingProperties.load(it)
                }
                storeFile new File(keyDir, 'control-release.jks')
                storePassword signingProperties.getProperty('storePassword')
                keyAlias signingProperties.getProperty('keyAlias')
                keyPassword signingProperties.getProperty('keyPassword')
            }
        }
    }
"""
s=s.replace("android {","android {\n"+config,1)
p.write_text(s,encoding='utf-8')
print('Gradle configured for reproducible private signing when secret exists')
