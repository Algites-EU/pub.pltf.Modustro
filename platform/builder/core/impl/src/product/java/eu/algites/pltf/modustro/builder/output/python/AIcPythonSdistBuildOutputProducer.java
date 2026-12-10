package eu.algites.pltf.modustro.builder.output.python;

import eu.algites.pltf.modustro.builder.output.model.AIcBuildOutputProductionPlan;
import eu.algites.pltf.modustro.builder.output.model.AIiBuildOutputProducer;
import eu.algites.pltf.modustro.builder.output.model.AInBuildOutputProductionInput;
import eu.algites.pltf.modustro.builder.output.model.AInBuildOutputProductionKind;
import eu.algites.pltf.modustro.builder.source.model.AIcPreparedSourceSet;
import java.util.Set;

/**
 * Built-in Phase-3 producer for python_sdist.
 */
public final class AIcPythonSdistBuildOutputProducer implements AIiBuildOutputProducer {

    /**
     * Creates the built-in Python source-distribution producer.
     */
    public AIcPythonSdistBuildOutputProducer() {
    }

    /**
     * Returns the TechnologyKind identifier.
     * @return TechnologyKind identifier
     */
    @Override
    public String technologyKind() {
        return "python";
    }

    /**
     * Returns the BuildOutputType identifier.
     * @return BuildOutputType identifier
     */
    @Override
    public String buildOutputType() {
        return "python_sdist";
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
            AInBuildOutputProductionKind.PYTHON_SDIST,
            aPreparedSourceSet,
            Set.of(AInBuildOutputProductionInput.PACKAGE_METADATA),
            Set.of("source_native_processing")
        );
    }
}
