(define (domain blocksworld-c4)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?b - block)
  )

  (:action pickup-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (or (not (heavy ?b)) (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (holding ?b) (not (table-full ?t)))
  )

  (:action putdown-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?b) (not (handempty ?c)) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (ontable ?b ?t) (not (holding ?b)) (clear ?b))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (or (not (heavy ?b1)) (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (not (on ?b1 ?b2)) (holding ?b1) (clear ?b2))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?b1) (not (handempty ?c)) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (on ?b1 ?b2) (not (holding ?b1)) (not (clear ?b2)) (clear ?b1))
  )
)
