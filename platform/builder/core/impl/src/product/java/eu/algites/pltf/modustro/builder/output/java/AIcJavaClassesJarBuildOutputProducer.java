package eu.algites.pltf.modustro.builder.output.java;

import eu.algites.pltf.modustro.builder.output.model.AIcBuildOutputProductionPlan;
import eu.algites.pltf.modustro.builder.output.model.AIiBuildOutputProducer;
import eu.algites.pltf.modustro.builder.output.model.AInBuildOutputProductionInput;
import eu.algites.pltf.modustro.builder.output.model.AInBuildOutputProductionKind;
import eu.algites.pltf.modustro.builder.source.model.AIcPreparedSourceSet;
import java.util.Set;

/**
 * Built-in Phase-3 producer for java_classes_jar.
 */
public final class AIcJavaClassesJarBuildOutputProducer implements AIiBuildOutputProducer {

    /**
     * Creates the built-in Java classes JAR producer.
     */
    public AIcJavaClassesJarBuildOutputProducer() {
    }

    /**
     * Returns the TechnologyKind identifier.
     * @return TechnologyKind identifier
     */
    @Override
    public String technologyKind() {
        return "java";
    }

    /**
     * Returns the BuildOutputType identifier.
     * @return BuildOutputType identifier
     */
    @Override
    public String buildOutputType() {
        return "java_classes_jar";
    }

    /**
     * Creates the portable production plan for the supplied prepared sources.
     *
     * @param aPreparedSourceSet prepared source set
     * @return build-output production plan
     */
    @Override
    public AIcBuildOutputProductionPlan createProductionPlan(AIcPreparedSourceSet aPreparedSourceSet) {
        return new AIcBuildOutputProductionPlan(
            technologyKind(),
            buildOutputType(),
            AInBuildOutputProductionKind.JAVA_CLASSES_JAR,
            aPreparedSourceSet,
            Set.of(AInBuildOutputProductionInput.COMPILE_DEPENDENCY_GRAPH),
            Set.of("source_native_processing", "dependency_resolution")
        );
    }
}
