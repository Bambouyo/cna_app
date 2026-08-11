<?php
/**
 * Template : catalogue des formations (vue façon Udemy).
 *
 * Variables disponibles : $formations (WP_Query), $categories (array de WP_Term).
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}
?>
<div class="sntpt-catalogue">
	<form class="sntpt-catalogue__filtres" method="get">
		<input type="search" name="sntpt_recherche" placeholder="<?php esc_attr_e( 'Rechercher une formation…', 'sntpt-formation' ); ?>" value="<?php echo isset( $_GET['sntpt_recherche'] ) ? esc_attr( wp_unslash( $_GET['sntpt_recherche'] ) ) : ''; ?>">
		<?php if ( ! empty( $categories ) && ! is_wp_error( $categories ) ) : ?>
			<select name="sntpt_cat">
				<option value=""><?php esc_html_e( 'Toutes les catégories', 'sntpt-formation' ); ?></option>
				<?php foreach ( $categories as $cat ) : ?>
					<option value="<?php echo esc_attr( $cat->slug ); ?>" <?php selected( isset( $_GET['sntpt_cat'] ) ? wp_unslash( $_GET['sntpt_cat'] ) : '', $cat->slug ); ?>>
						<?php echo esc_html( $cat->name ); ?>
					</option>
				<?php endforeach; ?>
			</select>
		<?php endif; ?>
		<button type="submit" class="sntpt-btn sntpt-btn--secondaire"><?php esc_html_e( 'Filtrer', 'sntpt-formation' ); ?></button>
	</form>

	<?php if ( $formations->have_posts() ) : ?>
		<div class="sntpt-grille-formations">
			<?php while ( $formations->have_posts() ) : $formations->the_post(); ?>
				<?php
				$fid = get_the_ID();
				$niveau = get_post_meta( $fid, '_sntpt_niveau', true );
				$duree  = get_post_meta( $fid, '_sntpt_duree_estimee', true );
				$instructeur_id = get_post_meta( $fid, '_sntpt_instructeur', true );
				$nb_lecons = count( SNTPT_Helpers::get_lecons_formation( $fid ) );
				?>
				<a class="sntpt-carte-formation" href="<?php the_permalink(); ?>">
					<div class="sntpt-carte-formation__image">
						<?php if ( has_post_thumbnail() ) : ?>
							<?php the_post_thumbnail( 'medium' ); ?>
						<?php else : ?>
							<div class="sntpt-carte-formation__image-placeholder"><span class="dashicons dashicons-welcome-learn-more"></span></div>
						<?php endif; ?>
					</div>
					<div class="sntpt-carte-formation__contenu">
						<h3><?php the_title(); ?></h3>
						<p class="sntpt-carte-formation__excerpt"><?php echo esc_html( wp_trim_words( get_the_excerpt(), 16 ) ); ?></p>
						<div class="sntpt-carte-formation__meta">
							<?php if ( $instructeur_id ) : ?>
								<span><?php echo esc_html( get_the_author_meta( 'display_name', $instructeur_id ) ); ?></span>
							<?php endif; ?>
							<?php if ( $duree ) : ?>
								<span>⏱ <?php echo esc_html( $duree ); ?></span>
							<?php endif; ?>
							<span>📚 <?php echo esc_html( $nb_lecons ); ?> <?php esc_html_e( 'leçons', 'sntpt-formation' ); ?></span>
						</div>
						<?php if ( $niveau ) : ?>
							<span class="sntpt-badge sntpt-badge--niveau"><?php echo esc_html( ucfirst( $niveau ) ); ?></span>
						<?php endif; ?>
					</div>
				</a>
			<?php endwhile; ?>
		</div>
		<?php wp_reset_postdata(); ?>
	<?php else : ?>
		<p class="sntpt-aucun-resultat"><?php esc_html_e( 'Aucune formation ne correspond à votre recherche.', 'sntpt-formation' ); ?></p>
	<?php endif; ?>
</div>
