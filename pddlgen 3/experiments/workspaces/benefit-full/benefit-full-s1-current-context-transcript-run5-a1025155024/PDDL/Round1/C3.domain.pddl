(define (domain crane-blocks-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - object)
    (flagged ?x - object)
    (handempty ?x - object)
    (heavy ?x - object)
    (heavy-capable ?x - object)
    (marked ?x - object)
    (on ?x1 - object ?x2 - object)
    (ontable ?x1 - object ?x2 - object)
    (sealed ?x - object)
    (table-full ?x - object)
  )

  (:action pickup-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pickup-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (heavy-capable ?c) (heavy ?b) (clear ?b) (ontable ?b ?t) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action pickup-block-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action pickup-block-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (heavy-capable ?c) (heavy ?b) (clear ?b) (on ?b ?under))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action putdown-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (not (handempty ?c)) (not (clear ?b)) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (ontable ?b ?t) (table-full ?t) (clear ?b))
  )

  (:action putdown-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (not (handempty ?c)) (not (clear ?b)) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (handempty ?c) (on ?b ?under) (not (clear ?under)) (clear ?b))
  )
)
