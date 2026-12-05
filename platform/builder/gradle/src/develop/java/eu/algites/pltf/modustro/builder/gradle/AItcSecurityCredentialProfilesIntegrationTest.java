package eu.algites.pltf.modustro.builder.gradle;

import eu.algites.lib.security.credentials.core.AIngCredentialType_1;
import eu.algites.lib.security.credentials.core.AIigConfigurationValueTypeVariantBooleanValue3_1;
import eu.algites.lib.security.credentials.core.AIigConfigurationValueTypeVariantStringValue1_1;
import eu.algites.lib.security.credentials.core.impl.AIcgdCredentialProfiles_1;
import eu.algites.tool.security.credentials.gradle.AIcGradleCredentialDocumentResolver;
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import org.testng.Assert;
import org.testng.annotations.Test;

/** Integration against the generated pub.lib.Security CredentialProfiles/Configuration SDO contracts. */
public class AItcSecurityCredentialProfilesIntegrationTest {
    private static final File FIXTURE = new File("security-credential-fixture.yml");

    private static AIcgdCredentialProfiles_1 parse(Map<String, String> values) {
        return AIcArtifactDirectoryMetadataResolverKt.AIcCredentialProfilesFromConfig(values, FIXTURE);
    }

    @Test
    public void securityProfilesAreTypedAndKeyedByIdAndEntryName() {
        var profiles = parse(Map.of(
            "CredentialProfiles.Profile.0.Id", "publisher",
            "CredentialProfiles.Profile.0.Type", "basic",
            "CredentialProfiles.Profile.0.Configuration.Entry.0.Name", "Username",
            "CredentialProfiles.Profile.0.Configuration.Entry.0.Choice.StringValue", "build-user",
            "CredentialProfiles.Profile.0.Configuration.Entry.1.Name", "Enabled",
            "CredentialProfiles.Profile.0.Configuration.Entry.1.Choice.BooleanValue", "true"
        ));
        Assert.assertEquals(profiles.getProfileList().size(), 1);
        var profile = profiles.getProfileList().get(0);
        Assert.assertEquals(profile.getId(), "publisher");
        Assert.assertEquals(profile.getType(), AIngCredentialType_1.BASIC);
        Assert.assertEquals(profile.getConfiguration().getEntryList().size(), 2);
        Assert.assertTrue(profile.getConfiguration().getEntryList().get(0).getChoice()
            instanceof AIigConfigurationValueTypeVariantStringValue1_1);
        Assert.assertTrue(profile.getConfiguration().getEntryList().get(1).getChoice()
            instanceof AIigConfigurationValueTypeVariantBooleanValue3_1);
        var adapted = AIcArtifactDirectoryMetadataResolverKt.AIcCredentialProfilesMapForOutput(profiles);
        var publisher = (Map<?, ?>) adapted.get("publisher");
        Assert.assertEquals(publisher.get("type"), "basic");
        Assert.assertEquals(((Map<?, ?>) publisher.get("configuration")).get("Username"), "build-user");
        Assert.assertEquals(((Map<?, ?>) publisher.get("configuration")).get("Enabled"), true);
    }

    @Test
    public void credentialInheritanceOverridesEntriesByNameWithoutMutatingProfilesToBeOverridden() {
        var locProfilesToBeOverridden = parse(Map.of(
            "CredentialProfiles.Profile.0.Id", "publisher",
            "CredentialProfiles.Profile.0.Type", "basic",
            "CredentialProfiles.Profile.0.Configuration.Entry.0.Name", "Username",
            "CredentialProfiles.Profile.0.Configuration.Entry.0.Choice.StringValue", "old",
            "CredentialProfiles.Profile.0.Configuration.Entry.1.Name", "Retries",
            "CredentialProfiles.Profile.0.Configuration.Entry.1.Choice.IntegerValue", "3"
        ));
        var locOverridingProfiles = parse(Map.of(
            "CredentialProfiles.Profile.0.Id", "publisher",
            "CredentialProfiles.Profile.0.Configuration.Entry.0.Name", "Username",
            "CredentialProfiles.Profile.0.Configuration.Entry.0.Choice.StringValue", "new",
            "CredentialProfiles.Profile.1.Id", "secondary",
            "CredentialProfiles.Profile.1.Type", "bearer"
        ));
        var locMerged = AIcArtifactDirectoryMetadataResolverKt.AIcMergeSecurityCredentialProfiles(locProfilesToBeOverridden, locOverridingProfiles);
        Assert.assertEquals(locMerged.getProfileList().size(), 2);
        var locPublisher = locMerged.getProfileList().get(0);
        Assert.assertEquals(locPublisher.getType(), AIngCredentialType_1.BASIC);
        var locEntries = locPublisher.getConfiguration().getEntryList();
        Assert.assertEquals(locEntries.size(), 2);
        Assert.assertEquals(((AIigConfigurationValueTypeVariantStringValue1_1) locEntries.get(0).getChoice()).getStringValue(), "new");
        Assert.assertEquals(((AIigConfigurationValueTypeVariantStringValue1_1)
            locProfilesToBeOverridden.getProfileList().get(0).getConfiguration().getEntryList().get(0).getChoice()).getStringValue(), "old");
        Assert.assertEquals(locMerged.getProfileList().get(1).getId(), "secondary");
        Assert.assertEquals(locProfilesToBeOverridden.getProfileList().size(), 1);
    }

    @Test
    public void securityShapeIsReadFromRealYamlSequence() throws Exception {
        Path yaml = Files.createTempFile("modustro-security-credentials", ".yml");
        try {
            Files.writeString(yaml, """
                CredentialProfiles:
                  Profile:
                    - Id: publishing
                      Type: bearer
                      Configuration:
                        Entry:
                          - Name: TokenPrefix
                            Choice:
                              StringValue: Bearer
                """);
            var raw = AIcArtifactDirectoryMetadataResolverKt.AIcReadSimpleYamlScalars(yaml.toFile());
            var profiles = AIcArtifactDirectoryMetadataResolverKt.AIcCredentialProfilesFromConfig(raw, yaml.toFile());
            Assert.assertEquals(profiles.getProfileList().get(0).getId(), "publishing");
            Assert.assertEquals(profiles.getProfileList().get(0).getType(), AIngCredentialType_1.BEARER);
        } finally {
            Files.deleteIfExists(yaml);
        }
    }

    @Test
    public void gradleCredentialValuesUseTheSecurityDocumentResolver() {
        String document = """
            {"Profile":[{"Id":"publisher","Basic":{
              "Username":{"Source":"direct_value","Value":"sample-user"},
              "Password":{"Source":"direct_value","Value":"sample-password"}}}]}
            """;
        var resolver = new AIcGradleCredentialDocumentResolver(document, Map.of(), Path.of("."), false);
        Assert.assertTrue(resolver.isAvailable());
        Assert.assertTrue(resolver.containsProfile("publisher"));
        Assert.assertEquals(resolver.resolveValue("publisher", "basic", "Username"), "sample-user");
        Assert.assertEquals(resolver.resolveValue("publisher", "basic", "Password"), "sample-password");
    }

    @Test
    public void rejectOldModustroMapAndMalformedSecurityEntries() {
        Assert.expectThrows(IllegalStateException.class, () -> parse(Map.of(
            "CredentialProfiles.publisher.Type", "basic")));
        Assert.expectThrows(IllegalArgumentException.class, () -> parse(Map.of(
            "CredentialProfiles.Profile.0.Id", "UPPERCASE")));
        Assert.expectThrows(IllegalArgumentException.class, () -> parse(Map.of(
            "CredentialProfiles.Profile.0.Id", "same",
            "CredentialProfiles.Profile.1.Id", "same")));
        Assert.expectThrows(IllegalArgumentException.class, () -> parse(Map.of(
            "CredentialProfiles.Profile.0.Id", "valid",
            "CredentialProfiles.Profile.0.Configuration.Entry.0.Name", "Token",
            "CredentialProfiles.Profile.0.Configuration.Entry.0.Choice.BooleanValue", "false",
            "CredentialProfiles.Profile.0.Configuration.Entry.0.Choice.StringValue", "x")));
    }
}
